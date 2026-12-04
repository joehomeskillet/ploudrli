using Ploudrli.DeviceService;

namespace Ploudrli.DeviceService.Tests;

public class SessionTests
{
    private const string Secret = "SYNTH-encryption-password";

    [Fact]
    public async Task Arrival_backs_up_then_applies_only_the_difference_and_reads_back()
    {
        var harness = Harness.Create();
        const string payload = "{\"desired_revision\":1,\"settings\":{\"power_saving\":{\"standby_after_minutes\":10}}}";
        harness.Channel.PayloadJson = payload;
        harness.Channel.Jobs = [Support.Job(JobKinds.ApplySettings, payload)];

        await harness.Session.HandleAsync(harness.Device.Serial, Support.Now, CancellationToken.None);

        Assert.Equal(["states", "jobs", "claim", "result:applied"], harness.Channel.Order);
        Assert.Equal(10, harness.Device.Settings.StandbyAfterMinutes);
        Assert.Equal(1, harness.Device.ApplyCalls);
        Assert.NotEqual(harness.Channel.Results[0].BeforeStateSha256, harness.Channel.Results[0].AfterStateSha256);
        Assert.Equal("Übertragen.", harness.Channel.Results[0].Detail);
        Assert.DoesNotContain(Secret, string.Join('\n', harness.Log), StringComparison.Ordinal);
    }

    [Fact]
    public async Task Matching_device_is_unchanged_and_a_repeat_reuses_the_claim_key()
    {
        var harness = Harness.Create();
        const string payload = "{\"desired_revision\":1,\"settings\":{\"power_saving\":{\"standby_after_minutes\":5}}}";
        harness.Channel.PayloadJson = payload;
        harness.Channel.Jobs = [Support.Job(JobKinds.ApplySettings, payload)];

        await harness.Session.HandleAsync(harness.Device.Serial, Support.Now, CancellationToken.None);
        await harness.Session.HandleAsync(harness.Device.Serial, Support.Now, CancellationToken.None);

        Assert.Equal(JobOutcomes.Unchanged, harness.Channel.Results[0].Outcome);
        Assert.Equal(0, harness.Device.ApplyCalls);
        Assert.Equal(harness.Channel.ClaimKeys[0], harness.Channel.ClaimKeys[1]);
        Assert.Equal(harness.Channel.ResultKeys[0], harness.Channel.ResultKeys[1]);
    }

    [Fact]
    public async Task Wrong_device_expired_job_and_bad_signature_do_not_claim_or_write()
    {
        var harness = Harness.Create();
        var snapshot = await harness.Adapter.ReadStateAsync(harness.Device.Serial, CancellationToken.None);
        const string payload = "{\"desired_revision\":1,\"settings\":{\"power_saving\":{\"standby_after_minutes\":10}}}";

        var wrong = Support.Job(JobKinds.ApplySettings, payload, serial: "SYNTH-08");
        Assert.Equal(JobOutcomes.Refused, await harness.Session.ExecuteAsync(snapshot, wrong, Support.Now, CancellationToken.None));

        var expired = Support.Job(JobKinds.ApplySettings, payload, expires: "2026-12-04T11:00:00Z");
        Assert.Equal(JobOutcomes.Refused, await harness.Session.ExecuteAsync(snapshot, expired, Support.Now, CancellationToken.None));

        var forged = Support.Job(JobKinds.ApplySettings, payload, signature: new string('b', 64));
        Assert.Equal(JobOutcomes.Refused, await harness.Session.ExecuteAsync(snapshot, forged, Support.Now, CancellationToken.None));

        Assert.DoesNotContain("claim", harness.Channel.Order);
        Assert.Equal(0, harness.Device.ApplyCalls);
        Assert.Equal(["Falsches Gerät.", "Auftrag abgelaufen.", "Signatur ungültig."], harness.Channel.Results.Select(item => item.Detail).ToArray());
    }

    [Fact]
    public async Task Pin_schema_and_expired_lease_leave_the_device_unchanged()
    {
        var harness = Harness.Create();
        var snapshot = await harness.Adapter.ReadStateAsync(harness.Device.Serial, CancellationToken.None);
        var pin = "{\"desired_revision\":1,\"pin\":\"1234-PIN-SECRET\",\"settings\":{\"power_saving\":{\"standby_after_minutes\":10}}}";
        harness.Channel.PayloadJson = pin;
        var pinJob = Support.Job(JobKinds.ApplySettings, pin);
        harness.Channel.Jobs = [pinJob];
        Assert.Equal(JobOutcomes.Refused, await harness.Session.ExecuteAsync(snapshot, pinJob, Support.Now, CancellationToken.None));

        var schema = "{\"desired_revision\":1,\"settings\":{\"pin_lock\":{\"enabled\":true}}}";
        harness.Channel.PayloadJson = schema;
        var schemaJob = Support.Job(JobKinds.ApplySettings, schema);
        harness.Channel.Jobs = [schemaJob];
        Assert.Equal(JobOutcomes.Refused, await harness.Session.ExecuteAsync(snapshot, schemaJob, Support.Now, CancellationToken.None));

        var good = "{\"desired_revision\":1,\"settings\":{\"power_saving\":{\"standby_after_minutes\":10}}}";
        harness.Channel.PayloadJson = good;
        harness.Channel.Lease = "2026-12-04T11:59:00Z";
        var leased = Support.Job(JobKinds.ApplySettings, good);
        harness.Channel.Jobs = [leased];
        Assert.Equal(JobOutcomes.Refused, await harness.Session.ExecuteAsync(snapshot, leased, Support.Now, CancellationToken.None));

        Assert.Equal(5, harness.Device.Settings.StandbyAfterMinutes);
        Assert.Equal(0, harness.Device.ApplyCalls);
        var text = string.Join('\n', harness.Log);
        Assert.DoesNotContain("1234-PIN-SECRET", text, StringComparison.Ordinal);
        Assert.DoesNotContain(Secret, text, StringComparison.Ordinal);
    }

    [Fact]
    public async Task Lost_device_is_unknown_and_a_rejected_write_stays_failed()
    {
        var harness = Harness.Create();
        const string payload = "{\"desired_revision\":1,\"settings\":{\"power_saving\":{\"standby_after_minutes\":10}}}";
        harness.Channel.PayloadJson = payload;
        var job = Support.Job(JobKinds.ApplySettings, payload);
        harness.Channel.Jobs = [job];
        harness.Device.LoseDuringWrite = true;
        var snapshot = await harness.Adapter.ReadStateAsync(harness.Device.Serial, CancellationToken.None);
        Assert.Equal(JobOutcomes.Unknown, await harness.Session.ExecuteAsync(snapshot, job, Support.Now, CancellationToken.None));
        Assert.Equal("", harness.Channel.Results[0].AfterStateSha256);

        harness.Device.LoseDuringWrite = false;
        harness.Device.FailNextWrite = true;
        Assert.True(harness.Adapter.Connect(harness.Device));
        snapshot = await harness.Adapter.ReadStateAsync(harness.Device.Serial, CancellationToken.None);
        Assert.Equal(JobOutcomes.Failed, await harness.Session.ExecuteAsync(snapshot, job, Support.Now, CancellationToken.None));
        Assert.Equal(5, harness.Device.Settings.StandbyAfterMinutes);
    }

    [Fact]
    public async Task Unsupported_value_is_partial_and_a_failed_first_write_does_not_continue()
    {
        var harness = Harness.Create(settings: new DeviceSettings());
        harness.Device.Capabilities["power_saving"] = false;
        const string partial = "{\"desired_revision\":1,\"settings\":{\"power_saving\":{\"standby_after_minutes\":10}}}";
        harness.Channel.PayloadJson = partial;
        var partialJob = Support.Job(JobKinds.ApplySettings, partial);
        harness.Channel.Jobs = [partialJob];
        var snapshot = await harness.Adapter.ReadStateAsync(harness.Device.Serial, CancellationToken.None);
        Assert.Equal(JobOutcomes.PartiallyApplied, await harness.Session.ExecuteAsync(snapshot, partialJob, Support.Now, CancellationToken.None));
        Assert.Equal(0, harness.Device.ApplyCalls);

        const string both = "{\"desired_revision\":2,\"settings\":{\"author_list\":{\"authors\":[\"SYNTH-A\"],\"default\":\"SYNTH-A\"},\"power_saving\":{\"standby_after_minutes\":10}}}";
        harness.Channel.PayloadJson = both;
        harness.Device.Capabilities["power_saving"] = true;
        harness.Device.FailNextWrite = true;
        var bothJob = Support.Job(JobKinds.ApplySettings, both);
        harness.Channel.Jobs = [bothJob];
        snapshot = await harness.Adapter.ReadStateAsync(harness.Device.Serial, CancellationToken.None);
        Assert.Equal(JobOutcomes.Failed, await harness.Session.ExecuteAsync(snapshot, bothJob, Support.Now, CancellationToken.None));
        Assert.Equal(1, harness.Device.ApplyCalls);
        Assert.Null(harness.Device.Settings.StandbyAfterMinutes);
    }

    [Fact]
    public async Task Open_import_transfer_blocks_a_write_and_encryption_password_is_not_logged()
    {
        var blocked = Harness.Create(new OpenLock());
        const string payload = "{\"desired_revision\":1,\"settings\":{\"power_saving\":{\"standby_after_minutes\":10}}}";
        blocked.Channel.PayloadJson = payload;
        var job = Support.Job(JobKinds.ApplySettings, payload);
        var snapshot = await blocked.Adapter.ReadStateAsync(blocked.Device.Serial, CancellationToken.None);
        Assert.Equal(JobOutcomes.Refused, await blocked.Session.ExecuteAsync(snapshot, job, Support.Now, CancellationToken.None));
        Assert.DoesNotContain("claim", blocked.Channel.Order);
        Assert.Equal(0, blocked.Device.ApplyCalls);

        var harness = Harness.Create(settings: new DeviceSettings { EncryptionEnabled = false });
        var secretPayload = "{\"desired_revision\":1,\"encryption_password\":\"" + Secret + "\",\"settings\":{\"recording_encryption\":{\"enabled\":true}}}";
        harness.Channel.PayloadJson = secretPayload;
        var secretJob = Support.Job(JobKinds.ApplySettings, secretPayload);
        harness.Channel.Jobs = [secretJob];
        snapshot = await harness.Adapter.ReadStateAsync(harness.Device.Serial, CancellationToken.None);
        Assert.Equal(JobOutcomes.Applied, await harness.Session.ExecuteAsync(snapshot, secretJob, Support.Now, CancellationToken.None));
        Assert.True(harness.Device.SawEncryptionPassword);
        Assert.True(harness.Device.Settings.EncryptionEnabled);
        Assert.DoesNotContain(Secret, harness.Device.Settings.Canonical(), StringComparison.Ordinal);
        Assert.DoesNotContain(Secret, string.Join('\n', harness.Log), StringComparison.Ordinal);
        Assert.DoesNotContain(Secret, harness.Channel.Results[0].Detail, StringComparison.Ordinal);
    }

    [Fact]
    public async Task Firmware_refuses_a_bad_package_and_an_unconfirmed_recording()
    {
        var harness = Harness.Create();
        harness.Device.Recordings.Add(new DeviceRecording { Name = "a.dss", Sha256 = new string('a', 64) });
        var same = Firmware("1.0.0", [1, 2, 3, 4], stored: true);
        harness.Channel.PayloadJson = same;
        harness.Channel.Firmware = [1, 2, 3, 4];
        var sameJob = Support.Job(JobKinds.UpdateFirmware, same);
        harness.Channel.Jobs = [sameJob];
        var snapshot = await harness.Adapter.ReadStateAsync(harness.Device.Serial, CancellationToken.None);
        Assert.Equal(JobOutcomes.Unchanged, await harness.Session.ExecuteAsync(snapshot, sameJob, Support.Now, CancellationToken.None));
        Assert.DoesNotContain("firmware", harness.Channel.Order);
        Assert.Equal(0, harness.Device.FirmwareCalls);

        var missing = Firmware("2.34", [1, 2, 3, 4], stored: false);
        harness.Channel.PayloadJson = missing;
        var missingJob = Support.Job(JobKinds.UpdateFirmware, missing);
        harness.Channel.Jobs = [missingJob];
        snapshot = await harness.Adapter.ReadStateAsync(harness.Device.Serial, CancellationToken.None);
        Assert.Equal(JobOutcomes.Refused, await harness.Session.ExecuteAsync(snapshot, missingJob, Support.Now, CancellationToken.None));
        Assert.Equal(0, harness.Device.FirmwareCalls);

        var bad = Firmware("2.34", [9, 9, 9, 9], stored: true);
        harness.Channel.PayloadJson = bad;
        harness.Channel.Firmware = [1, 2, 3, 4];
        var badJob = Support.Job(JobKinds.UpdateFirmware, bad);
        harness.Channel.Jobs = [badJob];
        snapshot = await harness.Adapter.ReadStateAsync(harness.Device.Serial, CancellationToken.None);
        Assert.Equal(JobOutcomes.Refused, await harness.Session.ExecuteAsync(snapshot, badJob, Support.Now, CancellationToken.None));
        Assert.Equal("1.0.0", harness.Device.FirmwareVersion);
        Assert.Equal(0, harness.Device.FirmwareCalls);
    }

    private static string Firmware(string version, byte[] bytes, bool stored)
    {
        var hash = CanonicalJson.Sha256Hex(bytes);
        var recording = new string('a', 64);
        return "{\"desired_revision\":1,\"package_id\":\"pkg-1\",\"recordings\":[{\"name\":\"a.dss\",\"sha256\":\""
            + recording + "\",\"stored\":" + (stored ? "true" : "false") + "}],\"sha256\":\"" + hash
            + "\",\"size\":" + bytes.Length + ",\"version\":\"" + version + "\"}";
    }
}
