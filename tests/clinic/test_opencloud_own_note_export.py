"""Real-app regressions for voluntary OpenCloud document export across all 4 recording types."""
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch
from uuid import uuid4

import pytest

from test_tpl_routes_documents import ROOT, _client, _with_text
from test_wp_v8_assignment_route import _user


def _run_subprocess(tmp_path, mode, arg=""):
    env = {
        **os.environ,
        "CLINIC_MODE": "1",
        "SPEAKR_SKIP_BACKGROUND_TASKS": "true",
        "PYTHONPATH": str(ROOT),
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'oc-own-note.db'}",
        "TRANSCRIPTION_BASE_URL": "http://127.0.0.1:9/v1",
        "UPLOAD_FOLDER": str(tmp_path / "uploads"),
    }
    cmd = [sys.executable, str(Path(__file__).resolve()), mode]
    if arg:
        cmd.append(arg)
    result = subprocess.run(
        cmd,
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize("kind", ["notiz", "sitzung", "patientengespraech", "bericht"])
def test_opencloud_document_export_by_recording_type(tmp_path, kind):
    _run_subprocess(tmp_path, "type", kind)


def test_opencloud_document_export_security_and_edge_cases(tmp_path):
    _run_subprocess(tmp_path, "matrix")


def _private_without_pool(author_id, kind):
    from src.clinic import revisions
    from src.clinic.models import ClinicDictation, ClinicOriginal
    from src.clinic.recording_type import PRIVATE_WEB_SOURCE
    from src.database import db
    from src.models import Recording

    rec = Recording(
        user_id=author_id,
        title=f"Synthetisch {kind}",
        status="COMPLETED",
        original_filename="s.wav",
        processing_source=PRIVATE_WEB_SOURCE,
    )
    db.session.add(rec)
    db.session.flush()
    row = ClinicDictation(
        recording_id=rec.id,
        author_user_id=author_id,
        pool_id=None,
        configured_recording_type=kind,
        version_counter=0,
    )
    db.session.add(row)
    db.session.flush()
    original = ClinicOriginal(
        dictation_id=row.id,
        content_hash="a" * 64,
        size_bytes=8,
        storage_key="syn",
        receipt="syn",
        origin_ref="synthetic",
    )
    db.session.add(original)
    db.session.flush()
    revisions.add_asr_revision(row, original, "Neutraler synthetischer Diktattext.", "synthetic")
    return row.id, rec.id


def _exercise_single_type(kind):
    from src.app import app
    from src.clinic import pools, routes_opencloud_export as export
    from src.database import db
    from src.init_db import initialize_database

    app.config.update(TESTING=True, WTF_CSRF_ENABLED=True)
    with app.app_context():
        initialize_database(app)
        admin = _user("admin", admin=True)
        owner = _user("owner")
        pool = pools.create_author_pool("Autoren", actor_id=admin).id
        pools.add_author_member(pool, owner, actor_id=admin)
        if kind == "bericht":
            did, _ = _with_text(owner, pool, kind="bericht", sent=True)
            pools.allow(owner, "pool", pool_id=pool, actions=("view", "edit", "export"), actor_id=admin)
        else:
            did, _ = _private_without_pool(owner, kind)
            pools.allow(owner, "own", actions=("export",), actor_id=admin)
        db.session.commit()

    client, headers = _client(app, owner)
    base = f"/api/clinic/v1/dictations/{did}/document"
    saved_reply = {"file_id": "f-1", "open_url": "https://synthetic.invalid/f/f-1"}
    written = []

    def write(folder, name, data, mime, *, on_reserved):
        on_reserved("f-1", datetime.now(timezone.utc) + timedelta(seconds=30))
        written.append((name, data))
        return saved_reply

    with (
        patch.object(export.opencloud_settings, "enabled", return_value=True),
        patch.object(export.opencloud_settings, "base_url", return_value="https://synthetic.invalid"),
        patch.object(export.opencloud_targets, "folder_key", return_value="folder-id"),
        patch.object(export.opencloud_upload, "save", side_effect=write),
        patch.object(export.opencloud_upload, "check_saved", return_value=saved_reply),
    ):
        empty_card = client.get(base)
        assert empty_card.status_code == 200
        assert empty_card.json["document"] is None
        assert empty_card.json["may_export"] is False, (kind, empty_card.json)
        no_doc_post = client.post(
            f"{base}/{uuid4()}/opencloud",
            headers=headers,
            json={"folder_id": "folder", "filename": "Leer.md", "format": "md", "operation_id": str(uuid4())},
        )
        assert no_doc_post.status_code == 403, (kind, no_doc_post.status_code)
        assert written == []

        created = client.post(
            base,
            headers=headers,
            json={"parent_document_id": None, "markdown": f"## Test {kind}\nSynthetisch {kind}.\n"},
        )
        assert created.status_code == 201
        version = created.json["document"]["id"]
        card = client.get(base)
        assert card.status_code == 200 and card.json["may_export"] is True, (kind, card.json)

        for fmt in ("md", "docx"):
            opid = str(uuid4())
            resp = client.post(
                f"{base}/{version}/opencloud",
                headers=headers,
                json={"folder_id": "folder", "filename": f"{kind}.{fmt}", "format": fmt, "operation_id": opid},
            )
            assert resp.status_code == 201, (kind, fmt, resp.status_code, resp.get_data(as_text=True))
            assert resp.json["state"] == "saved"
            poll = client.get(f"/api/clinic/v1/opencloud/operations/{opid}")
            assert poll.status_code == 200 and poll.json["state"] == "saved"
        assert written[0][0] == f"{kind}.md" and f"Synthetisch {kind}.".encode() in written[0][1]
        assert written[1][0] == f"{kind}.docx" and written[1][1] == client.get(f"{base}/{version}/docx").data


def _exercise_matrix():
    from src.app import app
    from src.clinic import (
        document_job,
        policy,
        pools,
        revisions,
        route_policy,
        routes_opencloud_export as export,
    )
    from src.clinic.identity import ClinicAccountPolicy
    from src.clinic.models import ClinicDictation
    from src.clinic.opencloud_transport import CloudError
    from src.database import db
    from src.init_db import initialize_database
    from src.models import User

    app.config.update(TESTING=True, WTF_CSRF_ENABLED=True)
    with app.app_context():
        initialize_database(app)
        assert route_policy.ROUTE_POLICY["clinic_opencloud_export.save"].kind == route_policy.AUTH
        assert route_policy.ROUTE_POLICY["clinic_opencloud_export.status"].kind == route_policy.AUTH
        assert route_policy.ROUTE_POLICY["clinic_dictation_documents.read_document"].kind == route_policy.AUTH

        admin = _user("admin", admin=True)
        owner = _user("owner")
        stranger = _user("stranger")
        other_author = _user("other_author")
        pool = pools.create_author_pool("Autoren", actor_id=admin).id
        other_pool = pools.create_author_pool("Andere", actor_id=admin).id
        pools.add_author_member(pool, owner, actor_id=admin)
        pools.add_author_member(other_pool, other_author, actor_id=admin)

        report_did, _ = _with_text(owner, pool, kind="bericht", sent=True)
        notiz_did, notiz_rec = _private_without_pool(owner, "notiz")
        sitzung_did, sitzung_rec = _with_text(owner, pool, kind="sitzung", sent=False)
        patient_did, patient_rec = _with_text(owner, pool, kind="patientengespraech", sent=False)
        trash_did, _ = _private_without_pool(owner, "notiz")
        notiz_rev = revisions.current_revision(db.session.get(ClinicDictation, notiz_did)).id
        db.session.commit()

        # Ordinary report checks still delegate to the application's policy adapter.
        with patch.dict(app.extensions, clinic_pool_policy=lambda *args: policy.Decision(False, "test_denial")):
            report = db.session.get(ClinicDictation, report_did)
            assert not document_job.may_use(db.session.get(User, owner), "view", report)

    owner_client, owner_headers = _client(app, owner)
    stranger_client, stranger_headers = _client(app, stranger)
    admin_client, admin_headers = _client(app, admin)

    def doc_url(did):
        return f"/api/clinic/v1/dictations/{did}/document"

    def oc_url(did, version):
        return f"{doc_url(did)}/{version}/opencloud"

    status_url = "/api/clinic/v1/opencloud/operations/"
    saved_reply = {"file_id": "f-1", "open_url": "https://synthetic.invalid/f/f-1"}
    written = []

    def write(folder, name, data, mime, *, on_reserved):
        on_reserved("f-1", datetime.now(timezone.utc) + timedelta(seconds=30))
        written.append((name, mime, data))
        return saved_reply

    def post_oc(client, headers, did, version, filename, fmt):
        return client.post(
            oc_url(did, version),
            headers=headers,
            json={
                "folder_id": "folder",
                "filename": filename,
                "format": fmt,
                "operation_id": str(uuid4()),
            },
        )

    with (
        patch.object(export.opencloud_settings, "enabled", return_value=True),
        patch.object(export.opencloud_settings, "base_url", return_value="https://synthetic.invalid"),
        patch.object(export.opencloud_targets, "folder_key", return_value="folder-id"),
        patch.object(export.opencloud_upload, "save", side_effect=write),
        patch.object(export.opencloud_upload, "check_saved", return_value=saved_reply),
    ):
        versions = {}
        for kind, did in (
            ("notiz", notiz_did),
            ("sitzung", sitzung_did),
            ("patientengespraech", patient_did),
            ("bericht", report_did),
            ("trash", trash_did),
        ):
            res = owner_client.post(
                doc_url(did),
                headers=owner_headers,
                json={"parent_document_id": None, "markdown": f"## Test {kind}\nSynthetischer Inhalt {kind}.\n"},
            )
            assert res.status_code == 201, (kind, res.get_data(as_text=True))
            versions[kind] = res.json["document"]["id"]

        # 1. Missing grant or non-matching grant (different pool / different author / non-export action).
        with app.app_context():
            wrong_pool_grant = pools.allow(owner, "pool", pool_id=other_pool, actions=("export",), actor_id=admin).id
            wrong_author_grant = pools.set_author_scope(
                owner, explicit_users=[other_author], actions=("export",), actor_id=admin
            )[0].id
            non_export_grant = pools.allow(owner, "own", actions=("view", "edit", "release"), actor_id=admin).id
            db.session.commit()

        for kind, did in (
            ("notiz", notiz_did),
            ("sitzung", sitzung_did),
            ("patientengespraech", patient_did),
            ("bericht", report_did),
        ):
            card = owner_client.get(doc_url(did))
            assert card.status_code == 200 and card.json["may_export"] is False, kind
            assert post_oc(owner_client, owner_headers, did, versions[kind], f"{kind}.md", "md").status_code == 403
            assert written == []

        assert admin_client.get(doc_url(report_did)).json["may_export"] is False
        assert post_oc(admin_client, admin_headers, report_did, versions["bericht"], "Admin.md", "md").status_code == 403

        # 2. Pool grant on 'pool' reaches pool-bound private dictations, not pool_id=None note.
        with app.app_context():
            for grant_id in (wrong_pool_grant, wrong_author_grant, non_export_grant):
                pools.revoke(grant_id, actor_id=admin)
            pool_grant = pools.allow(owner, "pool", pool_id=pool, actions=("export",), actor_id=admin).id
            pools.allow(stranger, "all", actions=("view", "play", "edit", "export", "audio_export"), actor_id=admin)
            pools.allow(admin, "all", actions=("view", "play", "edit", "export", "audio_export"), actor_id=admin)
            db.session.commit()

        assert owner_client.get(doc_url(notiz_did)).json["may_export"] is False
        assert post_oc(owner_client, owner_headers, notiz_did, versions["notiz"], "PoolNoMatch.md", "md").status_code == 403
        assert owner_client.get(doc_url(sitzung_did)).json["may_export"] is True
        assert post_oc(owner_client, owner_headers, sitzung_did, versions["sitzung"], "Sitzung.docx", "docx").status_code == 201
        assert owner_client.get(doc_url(patient_did)).json["may_export"] is True
        assert post_oc(owner_client, owner_headers, patient_did, versions["patientengespraech"], "Pat.md", "md").status_code == 201

        # Foreign user & admin with global grants remain locked out on all private types.
        for kind, did in (
            ("notiz", notiz_did),
            ("sitzung", sitzung_did),
            ("patientengespraech", patient_did),
        ):
            for c, h in ((stranger_client, stranger_headers), (admin_client, admin_headers)):
                assert c.get(doc_url(did)).status_code == 404
                assert post_oc(c, h, did, versions[kind], "X.md", "md").status_code == 404
            with app.app_context():
                row = db.session.get(ClinicDictation, did)
                assert not document_job.may_export_opencloud_document(db.session.get(User, stranger), row)
                assert not document_job.may_export_opencloud_document(db.session.get(User, admin), row)

        # 3. Grant from central policy provider works, and pool deny beats central grant.
        with app.app_context():
            pools.revoke(pool_grant, actor_id=admin)
            db.session.commit()
        policy.register_grant_provider(lambda uid: [policy.Grant("own", frozenset({"export"}))] if uid == owner else [])
        try:
            assert owner_client.get(doc_url(notiz_did)).json["may_export"] is True
            assert post_oc(owner_client, owner_headers, notiz_did, versions["notiz"], "Central.md", "md").status_code == 201
            with app.app_context():
                deny_export = pools.deny(owner, "own", actions=("export",), actor_id=admin).id
                db.session.commit()
            assert owner_client.get(doc_url(notiz_did)).json["may_export"] is False
            assert post_oc(owner_client, owner_headers, notiz_did, versions["notiz"], "Denied.md", "md").status_code == 403
            with app.app_context():
                pools.revoke(deny_export, actor_id=admin)
                db.session.commit()
        finally:
            policy.clear_providers()

        # 4. Pool grant works, and central Deny beats pool grant.
        with app.app_context():
            own_grant = pools.allow(owner, "own", actions=("export",), actor_id=admin).id
            db.session.commit()
        policy.register_grant_provider(
            lambda uid: [policy.Deny(recording_ids=frozenset({notiz_rec}))] if uid == owner else []
        )
        try:
            assert owner_client.get(doc_url(notiz_did)).status_code == 404
            assert post_oc(owner_client, owner_headers, notiz_did, versions["notiz"], "CentralDeny.md", "md").status_code == 404
            with app.app_context():
                assert not document_job.may_export_opencloud_document(
                    db.session.get(User, owner), db.session.get(ClinicDictation, notiz_did)
                )
        finally:
            policy.clear_providers()

        # 5. Missing read access (pool deny on 'view') blocks export even with export grant.
        with app.app_context():
            deny_view = pools.deny(owner, "own", actions=("view",), actor_id=admin).id
            db.session.commit()
        assert owner_client.get(doc_url(sitzung_did)).status_code == 404
        assert post_oc(owner_client, owner_headers, sitzung_did, versions["sitzung"], "NoView.md", "md").status_code == 404
        with app.app_context():
            assert not document_job.may_export_opencloud_document(
                db.session.get(User, owner), db.session.get(ClinicDictation, sitzung_did)
            )
            pools.revoke(deny_view, actor_id=admin)
            db.session.commit()

        # 6. Pre-PUT recheck and status recheck catch revoked grant & disabled account.
        count_before = len(written)
        revoked_op = str(uuid4())

        def revoke_before_put(folder, name, data, mime, *, on_reserved):
            with app.app_context():
                pools.revoke(own_grant, actor_id=admin)
                db.session.commit()
            on_reserved("f-revoked", datetime.now(timezone.utc) + timedelta(seconds=30))
            written.append((name, mime, data))
            return saved_reply

        with patch.object(export.opencloud_upload, "save", side_effect=revoke_before_put):
            resp = owner_client.post(
                oc_url(notiz_did, versions["notiz"]),
                headers=owner_headers,
                json={"folder_id": "folder", "filename": "Revoke.md", "format": "md", "operation_id": revoked_op},
            )
            assert resp.status_code == 403 and resp.json["error"] == "source_forbidden"
        assert len(written) == count_before
        assert owner_client.get(status_url + revoked_op).status_code == 403

        with app.app_context():
            own_grant = pools.allow(owner, "own", actions=("export",), actor_id=admin).id
            db.session.commit()
        disabled_op = str(uuid4())

        def disable_before_put(folder, name, data, mime, *, on_reserved):
            with app.app_context():
                db.session.get(ClinicAccountPolicy, owner).status = "disabled"
                db.session.commit()
            on_reserved("f-disabled", datetime.now(timezone.utc) + timedelta(seconds=30))
            written.append((name, mime, data))
            return saved_reply

        with patch.object(export.opencloud_upload, "save", side_effect=disable_before_put):
            resp = owner_client.post(
                oc_url(notiz_did, versions["notiz"]),
                headers=owner_headers,
                json={"folder_id": "folder", "filename": "Disabled.md", "format": "md", "operation_id": disabled_op},
            )
            assert resp.status_code == 404 and resp.json["error"] == "source_forbidden"
        assert len(written) == count_before
        assert owner_client.get(status_url + disabled_op).status_code == 404
        assert owner_client.get(doc_url(notiz_did)).status_code == 404

        with app.app_context():
            db.session.get(ClinicAccountPolicy, owner).status = "active"
            db.session.commit()

        # 7. Version change: stale version returns 409 on POST and on pre-PUT, never calling PUT.
        v2 = owner_client.post(
            doc_url(notiz_did),
            headers=owner_headers,
            json={"parent_document_id": versions["notiz"], "markdown": "## Test notiz\nGeänderte Version.\n"},
        )
        assert v2.status_code == 201
        stale = post_oc(owner_client, owner_headers, notiz_did, versions["notiz"], "Alt.md", "md")
        assert stale.status_code == 409 and stale.json["error"] == "stale_document"
        assert len(written) == count_before

        def update_version_before_put(folder, name, data, mime, *, on_reserved):
            owner_client.post(
                doc_url(notiz_did),
                headers=owner_headers,
                json={"parent_document_id": v2.json["document"]["id"], "markdown": "## Test notiz\nVersion 3.\n"},
            )
            on_reserved("f-stale", datetime.now(timezone.utc) + timedelta(seconds=30))
            written.append((name, mime, data))
            return saved_reply

        with patch.object(export.opencloud_upload, "save", side_effect=update_version_before_put):
            pre_put_stale = post_oc(
                owner_client, owner_headers, notiz_did, v2.json["document"]["id"], "Race.md", "md"
            )
            assert pre_put_stale.status_code == 409 and pre_put_stale.json["error"] == "stale_document"
        assert len(written) == count_before

        # 8. Trashed and purged private recordings stay blocked on card, POST, pre-PUT, and status.
        trash_op = str(uuid4())
        resp = owner_client.post(
            oc_url(trash_did, versions["trash"]),
            headers=owner_headers,
            json={"folder_id": "folder", "filename": "Vorher.md", "format": "md", "operation_id": trash_op},
        )
        assert resp.status_code == 201
        assert owner_client.post(f"/api/clinic/v1/recordings/{trash_did}/trash", headers=owner_headers).status_code == 204
        assert owner_client.get(doc_url(trash_did)).status_code == 404
        assert post_oc(owner_client, owner_headers, trash_did, versions["trash"], "Trashed.md", "md").status_code == 404
        assert owner_client.get(status_url + trash_op).status_code == 404
        purged_did = str(uuid4())
        assert owner_client.get(doc_url(purged_did)).status_code == 404
        assert post_oc(owner_client, owner_headers, purged_did, str(uuid4()), "Purged.md", "md").status_code == 404
        with app.app_context():
            assert not document_job.may_export_opencloud_document(
                db.session.get(User, owner), db.session.get(ClinicDictation, trash_did)
            )
            assert not document_job.may_export_opencloud_document(db.session.get(User, owner), None)

        # 9. Generic private export / audio_export / output channels / original downloads stay unchanged.
        with app.app_context():
            pools.allow(owner, "own", actions=("audio_export",), actor_id=admin)
            db.session.commit()
        for did, rec_id in (
            (notiz_did, notiz_rec),
            (sitzung_did, sitzung_rec),
            (patient_did, patient_rec),
        ):
            with app.app_context():
                assert not policy.decide(
                    policy.build_subject(owner), "export", policy.build_facts(rec_id, owner)
                ).allowed
                assert not policy.decide(
                    policy.build_subject(owner), "audio_export", policy.build_facts(rec_id, owner)
                ).allowed
            targets = owner_client.get(f"/api/clinic/v1/dictations/{did}/output-targets")
            assert targets.status_code == 200
            assert all((not row["available"]) and row["reason"] == "forbidden" for row in targets.json["targets"])
            assert owner_client.post(
                f"/api/clinic/v1/dictations/{did}/exports",
                headers=owner_headers | {"Idempotency-Key": str(uuid4())},
                json={"revision_id": notiz_rev, "format": "txt"},
            ).status_code == 404
            assert owner_client.get(f"/api/clinic/v1/dictations/{did}/clipboard/{notiz_rev}").status_code == 404
            assert owner_client.get(f"/api/clinic/v1/dictations/{did}/audio/original").status_code == 404
            assert owner_client.get(f"/audio/{rec_id}?download=true").status_code == 403
            assert owner_client.get(f"/api/clinic/v1/bundles/{did}/export").status_code == 404
        # Unchanged DOCX download for the owner still works.
        latest_notiz = owner_client.get(doc_url(notiz_did)).json["document"]["id"]
        assert owner_client.get(f"{doc_url(notiz_did)}/{latest_notiz}/docx").status_code == 200


if __name__ == "__main__":
    if sys.argv[1] == "type":
        _exercise_single_type(sys.argv[2])
    else:
        _exercise_matrix()
