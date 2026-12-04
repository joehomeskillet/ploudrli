"""Negative tests for the high findings of REVIEW-DM-02 (H1-H5).

Synthetic stations, devices, presets, import files and passwords only. Nothing here is
evidence for a real workstation, certificate, mTLS ingress, import agent or device.
"""

from datetime import timedelta

import pytest
from sqlalchemy.exc import IntegrityError

from src.app import db
from src.clinic import device_management as dm
from src.clinic.agent_channel import ChannelPolicy, ClinicAgentIntent, authenticate_agent
from src.clinic.agent_channel_ingest import begin_ingest
from tests.clinic import device_channel_support as support
from tests.clinic.device_channel_support import (
    OTHER_FINGERPRINT, REPORTED, TARGET, add_recording, audits, auto_job, claim, confirm_device, firmware_job,
    listed, mark_stored, observed, report, report_import_root, result, rows, send, state_item, the_device,
)

channel = support.channel


# --- H1: permission is an administrative binding, not a device report ----------------------------

def test_h1_an_unbound_station_neither_sees_nor_claims_a_device_it_reports(channel):
    assert report(channel, fingerprint=OTHER_FINGERPRINT).status_code == 200
    confirm_device(channel["user_id"], channel["station_id"])
    # The unbound station reports the device again: presence only. No automatic job, nothing listed.
    assert report(channel, fingerprint=OTHER_FINGERPRINT).status_code == 200
    assert rows(dm.ClinicDeviceJob) == []
    job = dm.enqueue_job(the_device().id, "read_state")
    db.session.commit()
    assert listed(channel, fingerprint=OTHER_FINGERPRINT) == []
    assert claim(channel, job.id, "claim-unbound-1", fingerprint=OTHER_FINGERPRINT).status_code == 403
    assert [(row.outcome, row.details["reason"]) for row in audits("device.job.finished")] == [
        ("denied", "station_is_not_bound_to_this_device")]
    # The bound station has not reported the device itself: present elsewhere is not present here.
    assert listed(channel) == []
    assert claim(channel, job.id, "claim-bound-1").status_code == 403
    # Its own report makes the device present at the bound station; the confirmed device also gets its preset.
    assert report(channel).status_code == 200
    assert sorted(item["kind"] for item in listed(channel)) == ["apply_settings", "read_state"]
    assert job.id in [item["job_id"] for item in listed(channel)]


def test_h1_replay_and_result_recheck_the_binding(channel):
    job_id = auto_job(channel)
    job = db.session.get(dm.ClinicDeviceJob, job_id)
    device_id = job.device_id
    first = claim(channel, job.id, "claim-unbind-1")
    assert first.status_code == 200 and "secret" not in first.get_json()
    db.session.rollback()
    lost = dm.unbind_station(device_id, channel["station_id"])
    db.session.commit()
    assert [row.id for row, _ in lost] == [job.id]
    replay = claim(channel, job.id, "claim-unbind-1")
    assert replay.status_code == 403
    assert "payload" not in replay.get_json()
    late, _ = result(channel, job.id, "result-secret-1", lease_id=first.get_json()["lease_id"], outcome="unknown")
    assert late.status_code == 403
    # The handover settled the begun write first: UNKNOWN and a read_state job, never a silent release.
    assert rows(dm.ClinicDeviceJob, id=job.id)[0].status == "UNKNOWN"
    assert len(rows(dm.ClinicDeviceJob, kind="read_state", status="OPEN")) == 1


# --- H2: result and write are bound to one lease generation --------------------------------------

def test_h2_a_late_result_of_an_older_lease_is_refused_after_a_new_claim(channel):
    assert report(channel).status_code == 200
    device_id = confirm_device(channel["user_id"], channel["station_id"])
    job = dm.enqueue_job(device_id, "read_state")
    db.session.commit()
    old = claim(channel, job.id, "claim-gen-1").get_json()
    db.session.rollback()
    db.session.get(dm.ClinicDeviceJob, job.id).lease_until = dm.utcnow() - timedelta(seconds=1)
    db.session.commit()
    new = claim(channel, job.id, "claim-gen-2").get_json()
    assert old["lease_id"] != new["lease_id"]
    late, _ = result(channel, job.id, "result-gen-1", lease_id=old["lease_id"], outcome="unchanged",
                     after=REPORTED, results=[])
    assert late.status_code == 409
    assert audits("device.job.finished")[-1].details["reason"] == "job_lease"
    done, _ = result(channel, job.id, "result-gen-2", lease_id=new["lease_id"], outcome="unchanged",
                     after=REPORTED, results=[])
    assert done.status_code == 200 and done.get_json() == {"status": "DONE"}


def test_h2_a_refusal_without_a_lease_cannot_close_a_job(channel):
    job_id = auto_job(channel)
    response, _ = result(channel, job_id, "result-unclaimed", lease_id="", outcome="refused", results=[])
    assert response.status_code == 409
    assert rows(dm.ClinicDeviceJob, id=job_id)[0].status == "OPEN"


def test_h2_listing_never_moves_a_lease_and_a_lost_write_is_reconciled_first(channel):
    job_id = auto_job(channel)
    assert claim(channel, job_id, "claim-lost-1").status_code == 200
    db.session.rollback()
    db.session.get(dm.ClinicDeviceJob, job_id).lease_until = dm.utcnow() - timedelta(seconds=1)
    db.session.commit()
    assert listed(channel) == []
    assert rows(dm.ClinicDeviceJob, id=job_id)[0].status == "CLAIMED"
    # The next state report settles under the device lock: UNKNOWN plus read_state, both audited.
    assert report(channel).status_code == 200
    assert rows(dm.ClinicDeviceJob, id=job_id)[0].status == "UNKNOWN"
    assert [item["kind"] for item in listed(channel)] == ["read_state"]
    changed = [row.details for row in audits("admin.device.changed")]
    assert {"fields": ["job_unknown"], "device_id": the_device().id, "job_id": job_id} in changed


# --- H3: automatic transfer only for a confirmed device, no repeat after a failed attempt ----------

def test_h3_new_or_unassigned_devices_get_no_automatic_job(channel):
    assert report(channel).status_code == 200
    assert rows(dm.ClinicDeviceJob) == []
    confirm_device(channel["user_id"], channel["station_id"], assign=False)
    assert report(channel).status_code == 200
    assert rows(dm.ClinicDeviceJob) == []
    assert the_device().profile_id is None
    dm.replace_assignments(the_device().id, [channel["user_id"]], "personal", channel["user_id"])
    db.session.commit()
    assert report(channel).status_code == 200
    jobs = rows(dm.ClinicDeviceJob)
    assert [(row.kind, row.trigger, row.desired_revision) for row in jobs] == [("apply_settings", "auto", 1)]
    assert [row.details for row in audits("admin.device.job_created")] == [{
        "device_id": the_device().id, "job_id": jobs[0].id, "kind": "apply_settings", "desired_revision": 1,
        "trigger": "auto"}]


@pytest.mark.parametrize("outcome", ["failed", "refused", "unknown"])
def test_h3_a_failed_attempt_is_not_repeated_for_the_same_revision(channel, outcome):
    job_id = auto_job(channel)
    claimed = claim(channel, job_id, "claim-fail-1").get_json()
    results = [{"key": "power_saving", "status": "failed"}] if outcome == "failed" else []
    response, _ = result(channel, job_id, "result-fail-1", lease_id=claimed["lease_id"], outcome=outcome,
                         after=REPORTED, results=results)
    assert response.status_code == 200, response.get_data(as_text=True)
    if outcome == "unknown":
        recovery = rows(dm.ClinicDeviceJob, kind="read_state")[0]
        read = claim(channel, recovery.id, "claim-read-1").get_json()
        done, _ = result(channel, recovery.id, "result-read-1", lease_id=read["lease_id"], outcome="unchanged",
                         after=REPORTED, results=[])
        assert done.status_code == 200
    for _ in range(2):
        assert report(channel).status_code == 200
    assert [row.id for row in rows(dm.ClinicDeviceJob, kind="apply_settings")] == [job_id]
    later = dm.utcnow() + dm._AUTO_BACKOFF + timedelta(minutes=1)
    assert dm.auto_blocked(the_device().id, 1, later)
    # A new preset revision is a new attempt.
    db.session.rollback()
    dm.ClinicDeviceProfile.query.one().revision = 2
    db.session.commit()
    assert report(channel).status_code == 200
    assert sorted(row.desired_revision for row in rows(dm.ClinicDeviceJob, kind="apply_settings")) == [1, 2]


def test_h3_unanswered_automatic_jobs_back_off_and_stop(channel):
    assert report(channel).status_code == 200
    device_id = confirm_device(channel["user_id"], channel["station_id"])
    now = dm.utcnow()
    for attempt in range(3):
        assert not dm.auto_blocked(device_id, 1, now)
        job = dm.enqueue_job(device_id, "apply_settings", desired_revision=1, expected_settings=TARGET, now=now,
                             ttl=timedelta(minutes=1))
        now += timedelta(minutes=2)
        dm._refresh_job(job, now)
        assert job.status == "EXPIRED"
        assert dm.auto_blocked(device_id, 1, now)
        now += dm._AUTO_BACKOFF * 2 ** attempt
    assert dm.auto_blocked(device_id, 1, now + timedelta(days=30))
    assert not dm.auto_blocked(device_id, 2, now)


# --- H4: partial results and read-backs keep the actual state ----------------------------------

def test_h4_a_partial_result_stores_the_actual_read_back_and_each_setting(channel):
    reported = {"power_saving": {"standby_after_minutes": 5}, "recording_encryption": {"enabled": True}}
    capabilities = {"power_saving": True, "recording_encryption": True}
    assert report(channel, state_item(settings=reported, capabilities=capabilities)).status_code == 200
    device_id = confirm_device(channel["user_id"], channel["station_id"])
    wanted = {"power_saving": {"standby_after_minutes": 10}, "recording_encryption": {"enabled": False}}
    job = dm.enqueue_job(device_id, "apply_settings", desired_revision=4, expected_settings=wanted,
                         created_by=channel["user_id"])
    db.session.commit()
    lease_id = claim(channel, job.id, "claim-partial-1", reported).get_json()["lease_id"]
    actual = {"power_saving": {"standby_after_minutes": 10}, "recording_encryption": {"enabled": True}}
    applied = {"key": "power_saving", "status": "applied"}

    def post(key, results):
        body = {"outcome": "partially_applied", "results": results, "before_state_sha256": observed(reported),
                "after_state_sha256": observed(actual), "firmware_version_after": "1.0.0", "detail": "Teilweise.",
                "after_state": state_item(settings=actual, capabilities=capabilities), "lease_id": lease_id}
        return send(channel, "post", f"/jobs/{job.id}/result", body, key=key)

    assert post("result-partial-0", [applied, {"key": "recording_encryption", "status": "applied"}]).status_code == 409
    assert send(channel, "post", f"/jobs/{job.id}/write-permit", {"lease_id": lease_id}).status_code == 200
    assert post("result-partial-0", [applied, {"key": "recording_encryption", "status": "applied"}]).status_code == 409
    accepted = post("result-partial-1", [applied, {"key": "recording_encryption", "status": "failed"}])
    assert accepted.status_code == 200 and accepted.get_json() == {"status": "FAILED"}
    stored = rows(dm.ClinicDeviceJob, id=job.id)[0]
    assert stored.result == {"outcome": "partially_applied",
                             "results": [applied, {"key": "recording_encryption", "status": "failed"}]}
    after = db.session.get(dm.ClinicDeviceState, stored.after_state_id)
    assert (after.settings, after.lease_id) == (actual, stored.lease_id)


def test_h4_unknown_is_resolved_only_by_a_fresh_lease_bound_read_back(channel):
    job_id = auto_job(channel)
    lease_id = claim(channel, job_id, "claim-unknown-1").get_json()["lease_id"]
    assert result(channel, job_id, "result-unknown-1", lease_id=lease_id, outcome="unknown")[0].status_code == 200
    original = dm.latest_state(the_device().id, channel["station_id"])
    original_id, original_time = original.id, original.reported_at
    # A plain state report is not a read-back: writes stay blocked.
    assert report(channel).status_code == 200
    with pytest.raises(dm.DeviceManagementError, match="reconciliation"):
        dm.enqueue_job(the_device().id, "apply_settings", desired_revision=9, expected_settings=TARGET)
    recovery = rows(dm.ClinicDeviceJob, kind="read_state")[0]
    read = claim(channel, recovery.id, "claim-unknown-2").get_json()
    done, _ = result(channel, recovery.id, "result-unknown-2", lease_id=read["lease_id"], outcome="unchanged",
                     after=REPORTED, results=[])
    assert done.status_code == 200
    finished = rows(dm.ClinicDeviceJob, id=recovery.id)[0]
    evidence = db.session.get(dm.ClinicDeviceState, finished.after_state_id)
    assert evidence.id != original_id and evidence.lease_id == finished.lease_id
    assert db.session.get(dm.ClinicDeviceState, original_id).reported_at == original_time
    assert dm.enqueue_job(the_device().id, "apply_settings", desired_revision=9, expected_settings=TARGET).status == "OPEN"


# --- H5: writes wait for a reliable, closed import source ------------------------------------------

def test_h5_writes_wait_without_a_reliable_import_status(channel):
    assert report(channel).status_code == 200
    device_id = confirm_device(channel["user_id"], channel["station_id"], link_import=False)
    job = dm.enqueue_job(device_id, "apply_settings", desired_revision=1, expected_settings=TARGET)
    db.session.commit()
    assert [item["import_transfer_open"] for item in listed(channel)] == [True]
    assert claim(channel, job.id, "claim-import-1").status_code == 409
    db.session.rollback()
    db.session.get(dm.ClinicDevice, device_id).import_root_id = "synthetic-root"
    report_import_root(at=dm.utcnow() - dm.PRESENT - timedelta(seconds=5))
    db.session.commit()
    assert claim(channel, job.id, "claim-import-2").status_code == 409
    report_import_root()
    add_recording(channel["user_id"], "open.dss", stored=False)
    db.session.commit()
    assert claim(channel, job.id, "claim-import-3").status_code == 409
    mark_stored(channel["user_id"], "open.dss")
    db.session.commit()
    assert [item["import_transfer_open"] for item in listed(channel)] == [False]
    assert claim(channel, job.id, "claim-import-4").status_code == 200


def test_h5_the_write_permit_rechecks_import_and_lease_before_each_write(channel):
    job_id = auto_job(channel)
    lease_id = claim(channel, job_id, "claim-permit-1").get_json()["lease_id"]
    permit = send(channel, "post", f"/jobs/{job_id}/write-permit", {"lease_id": lease_id})
    assert permit.status_code == 200 and permit.get_json()["import_transfer_open"] is False
    add_recording(channel["user_id"], "late.dss", stored=False)
    db.session.commit()
    assert send(channel, "post", f"/jobs/{job_id}/write-permit", {"lease_id": lease_id}).status_code == 409
    assert audits("device.job.finished")[-1].details["reason"] == "import_transfer_is_open_or_not_reported"
    mark_stored(channel["user_id"], "late.dss")
    db.session.commit()
    assert send(channel, "post", f"/jobs/{job_id}/write-permit", {"lease_id": "other-lease"}).status_code == 409
    db.session.rollback()
    db.session.get(dm.ClinicDeviceJob, job_id).lease_until = dm.utcnow() - timedelta(seconds=1)
    db.session.commit()
    assert send(channel, "post", f"/jobs/{job_id}/write-permit", {"lease_id": lease_id}).status_code == 409


def test_h5_ingest_start_waits_for_a_lease_bound_recovery(channel):
    job_id = auto_job(channel)
    lease_id = claim(channel, job_id, "claim-import-guard").get_json()["lease_id"]
    assert send(channel, "post", f"/jobs/{job_id}/write-permit", {"lease_id": lease_id}).status_code == 200

    agent = support.import_agent()
    principal = authenticate_agent(agent.credential_fingerprint)
    digest = add_recording(channel["user_id"], "during-write.dss", stored=False)
    intent = ClinicAgentIntent(agent_id=agent.id, source_id="src-during-write.dss", snapshot_version="v1",
                               created_by_user_id=channel["user_id"], expires_at=dm.utcnow() + timedelta(minutes=10))
    db.session.add(intent)
    db.session.commit()
    intent_id = intent.id
    policy = ChannelPolicy(master_secret=support.MASTER)

    def start_import():
        return begin_ingest(principal, policy, intent_id=intent_id, declared_size=1, declared_sha256=digest,
                            idempotency_key="current-import")

    with pytest.raises(IntegrityError, match="device write holds the import source"):
        start_import()
    assert result(channel, job_id, "result-unknown-guard", lease_id=lease_id, outcome="unknown")[0].status_code == 200
    with pytest.raises(IntegrityError, match="device write holds the import source"):
        start_import()
    recovery = rows(dm.ClinicDeviceJob, kind="read_state")[0]
    read = claim(channel, recovery.id, "claim-recover-guard").get_json()
    assert result(channel, recovery.id, "result-recover-guard", lease_id=read["lease_id"],
                  outcome="unchanged", after=REPORTED, results=[])[0].status_code == 200
    assert start_import()["state"] == "RECEIVING"


def test_h5_firmware_gets_a_fresh_recording_list_and_keeps_the_settings_it_read(channel):
    assert report(channel).status_code == 200
    device_id = confirm_device(channel["user_id"], channel["station_id"])
    job, _ = firmware_job(channel, device_id)
    claimed = claim(channel, job.id, "claim-fw-1").get_json()
    assert set(claimed["payload"]) == {"desired_revision", "package_id", "version", "sha256", "size"}
    add_recording(channel["user_id"], "a.dss", stored=True)
    db.session.commit()
    permit = send(channel, "post", f"/jobs/{job.id}/write-permit", {"lease_id": claimed["lease_id"]}).get_json()
    assert [item["name"] for item in permit["recordings"]] == ["a.dss"]
    reset = {"power_saving": {"standby_after_minutes": 30}}
    body = {"outcome": "applied", "results": [{"key": "firmware", "status": "applied"}],
            "before_state_sha256": observed(REPORTED), "after_state_sha256": observed(reset, "2.0.0"),
            "after_state": state_item(settings=reset, firmware="2.0.0"), "firmware_version_after": "2.0.0",
            "detail": "Aktualisiert.", "lease_id": claimed["lease_id"]}
    done = send(channel, "post", f"/jobs/{job.id}/result", body, key="result-fw-1")
    assert done.status_code == 200, done.get_data(as_text=True)
    stored = rows(dm.ClinicDeviceJob, id=job.id)[0]
    assert db.session.get(dm.ClinicDeviceState, stored.after_state_id).settings == reset
