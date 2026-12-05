using System.Net;
using System.Text;
using System.Text.Json;
using Ploudrli.DeviceService;

namespace Ploudrli.DeviceService.Tests;

/// <summary>Negative tests for the device-service side of REVIEW-DM-02 (synthetic simulator only).</summary>
public class SecurityTests
{
    private const string Secret = "SYNTH-encryption-password";
    private const string Standby10 = "{\"desired_revision\":1,\"settings\":{\"power_saving\":{\"standby_after_minutes\":10}}}";
    private const string AuthorsAndStandby = "{\"desired_revision\":2,\"settings\":{\"author_list\":{\"authors\":[\"SYNTH-A\"],\"default\":\"SYNTH-A\"},\"power_saving\":{\"standby_after_minutes\":10}}}";
    private const string EncryptionOn = "{\"desired_revision\":1,\"settings\":{\"recording_encryption\":{\"enabled\":true}}}";

    private static async Task<(Harness Harness, string Outcome)> Run(string payload, Action<Harness>? arrange = null, string kind = JobKinds.ApplySettings, DeviceSettings? settings = null)
    {
        var harness = Harness.Create(settings: settings);
        harness.Channel.PayloadJson = payload;
        var job = Support.Job(kind, payload);
        harness.Channel.Jobs = [job];
        arrange?.Invoke(harness);
        var snapshot = await harness.Adapter.ReadStateAsync(harness.Device.Serial, CancellationToken.None);
        return (harness, await harness.Session.ExecuteAsync(snapshot, job, Support.Now, CancellationToken.None));
    }

    [Fact]
    public async Task H1_a_claim_answer_for_another_station_is_refused_without_a_write()
    {
        var (harness, outcome) = await Run(Standby10, item => item.Channel.ClaimStation = "station-2");
        Assert.Equal(JobOutcomes.Refused, outcome);
        Assert.Equal(0, harness.Device.ApplyCalls);
        Assert.Equal(Support.LeaseId, harness.Channel.Results[0].LeaseId);
    }

    [Fact]
    public async Task H2_the_clock_is_read_before_each_write_and_the_result_names_the_lease()
    {
        // Every clock reading takes two minutes: the second write would start after the lease.
        var (harness, outcome) = await Run(AuthorsAndStandby, item =>
        {
            item.Clock.Step = TimeSpan.FromMinutes(2);
            item.Channel.Lease = Support.Now.AddMinutes(5).ToString("yyyy-MM-dd'T'HH:mm:ss'Z'", System.Globalization.CultureInfo.InvariantCulture);
        }, settings: new DeviceSettings());
        Assert.Equal(JobOutcomes.PartiallyApplied, outcome);
        Assert.Equal(1, harness.Device.ApplyCalls);
        Assert.Single(harness.Channel.Permits);
        var result = harness.Channel.Results[0];
        Assert.Equal(Support.LeaseId, result.LeaseId);
        Assert.Equal(["author_list:applied", "power_saving:failed"], result.Results.Select(row => row.Key + ":" + row.Status).ToArray());
    }

    [Fact]
    public async Task H2_firmware_is_not_written_when_the_lease_ends_during_the_download()
    {
        var bytes = new byte[] { 1, 2, 3, 4 };
        var payload = "{\"desired_revision\":1,\"package_id\":\"pkg-1\",\"sha256\":\"" + CanonicalJson.Sha256Hex(bytes)
            + "\",\"size\":4,\"version\":\"2.34\"}";
        var (harness, outcome) = await Run(payload, item =>
        {
            item.Channel.Firmware = bytes;
            item.Channel.OnDownload = () => item.Clock.Now = Support.Now.AddHours(2);
        }, JobKinds.UpdateFirmware);
        Assert.Equal(JobOutcomes.Refused, outcome);
        Assert.Contains("firmware", harness.Channel.Order);
        Assert.Single(harness.Channel.Permits);
        Assert.Equal(0, harness.Device.FirmwareCalls);
        Assert.Equal("1.0.0", harness.Device.FirmwareVersion);
    }

    [Fact]
    public async Task H3_an_open_import_in_the_job_list_defers_without_claim_or_result()
    {
        var harness = Harness.Create();
        harness.Channel.PayloadJson = Standby10;
        harness.Channel.Jobs = [Support.Job(JobKinds.ApplySettings, Standby10, importOpen: true)];
        await harness.Session.HandleAsync(harness.Device.Serial, Support.Now, CancellationToken.None);
        Assert.Equal(["states", "jobs"], harness.Channel.Order);
        Assert.Empty(harness.Channel.Results);
        Assert.Equal(0, harness.Device.ApplyCalls);
    }

    [Fact]
    public async Task H4_an_interrupted_write_reports_the_actual_read_back_and_each_setting()
    {
        var (harness, outcome) = await Run(AuthorsAndStandby, item => item.Channel.PermitsAllowed = 1, settings: new DeviceSettings { StandbyAfterMinutes = 5 });
        Assert.Equal(JobOutcomes.PartiallyApplied, outcome);
        var result = harness.Channel.Results[0];
        Assert.NotNull(result.AfterState);
        using var after = JsonDocument.Parse(result.AfterState!.SettingsJson);
        var settings = DeviceSettings.Parse(after.RootElement);
        Assert.Equal(["SYNTH-A"], settings.Authors);
        Assert.Equal(5, settings.StandbyAfterMinutes);
        Assert.Equal(harness.Device.Settings.Canonical(), settings.Canonical());
        Assert.NotEqual("", result.AfterStateSha256);
        Assert.Equal(["author_list:applied", "power_saving:failed"], result.Results.Select(row => row.Key + ":" + row.Status).ToArray());
    }

    [Fact]
    public async Task H4_a_read_state_job_reads_the_device_again_after_its_claim()
    {
        var harness = Harness.Create();
        const string payload = "{\"desired_revision\":null,\"firmware_package_id\":null,\"settings\":null}";
        harness.Channel.PayloadJson = payload;
        var job = Support.Job(JobKinds.ReadState, payload);
        harness.Channel.Jobs = [job];
        var snapshot = await harness.Adapter.ReadStateAsync(harness.Device.Serial, CancellationToken.None);
        harness.Device.Settings = new DeviceSettings { StandbyAfterMinutes = 30 };
        Assert.Equal(JobOutcomes.Unchanged, await harness.Session.ExecuteAsync(snapshot, job, Support.Now, CancellationToken.None));
        var result = harness.Channel.Results[0];
        Assert.Contains("30", result.AfterState!.SettingsJson, StringComparison.Ordinal);
        Assert.NotEqual(snapshot.StateHash(), result.AfterStateSha256);
    }

    [Fact]
    public async Task H5_import_in_the_claim_or_a_refused_permit_stops_the_write()
    {
        var (claimOpen, outcome) = await Run(Standby10, item => item.Channel.ClaimImportOpen = true);
        Assert.Equal(JobOutcomes.Refused, outcome);
        Assert.Equal(0, claimOpen.Device.ApplyCalls);

        var (denied, deniedOutcome) = await Run(Standby10, item => item.Channel.PermitsAllowed = 0);
        Assert.Equal(JobOutcomes.Refused, deniedOutcome);
        Assert.Equal(0, denied.Device.ApplyCalls);
        Assert.Single(denied.Channel.Permits);
    }

    [Fact]
    public async Task H5_firmware_uses_the_fresh_recording_list_of_the_permit()
    {
        var bytes = new byte[] { 1, 2, 3, 4 };
        var payload = "{\"desired_revision\":1,\"package_id\":\"pkg-1\",\"sha256\":\"" + CanonicalJson.Sha256Hex(bytes)
            + "\",\"size\":4,\"version\":\"2.34\"}";
        var (harness, outcome) = await Run(payload, item =>
        {
            item.Channel.OnDownload = () =>
                item.Device.Recordings.Add(new DeviceRecording { Name = "new.dss", Sha256 = new string('b', 64) });
            item.Channel.Firmware = bytes;
            item.Channel.PermitRecordings = [new StoredRecording("old.dss", new string('a', 64), true)];
        }, JobKinds.UpdateFirmware);
        Assert.Equal(JobOutcomes.Refused, outcome);
        Assert.Contains("firmware", harness.Channel.Order);
        Assert.Equal(2, harness.Channel.Permits.Count);
        Assert.Equal(0, harness.Device.FirmwareCalls);
        Assert.Equal("Eine Aufnahme ist noch nicht in Ploudrli.", harness.Channel.Results[0].Detail);
    }

    [Fact]
    public async Task M1_encryption_cannot_be_enabled_and_a_password_field_is_rejected()
    {
        var (harness, outcome) = await Run(EncryptionOn, settings: new DeviceSettings { EncryptionEnabled = false });
        Assert.Equal(JobOutcomes.Refused, outcome);
        Assert.Equal(0, harness.Device.ApplyCalls);
        Assert.False(harness.Device.Settings.EncryptionEnabled);

        var inside = "{\"desired_revision\":1,\"encryption_password\":\"" + Secret + "\",\"settings\":{\"recording_encryption\":{\"enabled\":false}}}";
        var (payloadSecret, payloadOutcome) = await Run(inside);
        Assert.Equal(JobOutcomes.Refused, payloadOutcome);
        Assert.Equal(0, payloadSecret.Device.ApplyCalls);
        Assert.DoesNotContain(Secret, string.Join('\n', payloadSecret.Log), StringComparison.Ordinal);
    }

    [Fact]
    public void M2_legacy_claim_secret_is_rejected_without_exposing_its_value()
    {
        var job = Support.Job(JobKinds.ApplySettings, Standby10);
        var claim = Support.ClaimJson(job, Standby10);
        var legacy = claim[..^1] + ",\"secret\":{\"encryption_password\":\"" + Secret + "\"}}";
        var error = Assert.Throws<SchemaException>(() => ClaimedJob.Parse(legacy));
        Assert.DoesNotContain(Secret, error.ToString(), StringComparison.Ordinal);
        Assert.Null(typeof(ClaimedJob).GetProperty("Secret"));
        Assert.Null(typeof(IDeviceLog).GetMethod("Note"));
    }

    [Fact]
    public async Task M3_a_job_signed_with_the_previous_station_key_is_refused_before_the_claim()
    {
        var harness = Harness.Create();
        harness.Channel.PayloadJson = Standby10;
        var oldKey = Encoding.ASCII.GetBytes(new string('o', 32));
        var job = Support.Job(JobKinds.ApplySettings, Standby10, key: oldKey);
        harness.Channel.Jobs = [job];
        var snapshot = await harness.Adapter.ReadStateAsync(harness.Device.Serial, CancellationToken.None);
        Assert.Equal(JobOutcomes.Refused, await harness.Session.ExecuteAsync(snapshot, job, Support.Now, CancellationToken.None));
        Assert.DoesNotContain("claim", harness.Channel.Order);
        Assert.Contains("Signatur ungültig.", harness.Log);
        Assert.Empty(harness.Channel.Results);
    }

    [Fact]
    public async Task M4_a_result_that_could_not_be_sent_is_sent_again_unchanged_under_the_same_key()
    {
        var harness = Harness.Create();
        harness.Channel.PayloadJson = Standby10;
        harness.Channel.Jobs = [Support.Job(JobKinds.ApplySettings, Standby10)];
        harness.Channel.ResultFailures = 1;
        await Assert.ThrowsAsync<DeviceChannelException>(() => harness.Session.HandleAsync(harness.Device.Serial, Support.Now, CancellationToken.None));
        await harness.Session.HandleAsync(harness.Device.Serial, Support.Now, CancellationToken.None);
        Assert.Single(harness.Channel.ClaimKeys);
        Assert.Equal(1, harness.Device.ApplyCalls);
        Assert.Equal(harness.Channel.ResultKeys[0], harness.Channel.ResultKeys[1]);
        Assert.Same(harness.Channel.Results[0], harness.Channel.Results[1]);
    }

    [Fact]
    public async Task M5_one_cycle_reports_all_devices_once_and_the_server_can_slow_the_station_down()
    {
        var harness = Harness.Create();
        var second = Support.Device(serial: "SYNTH-08");
        Assert.True(harness.Adapter.Connect(second));
        await harness.Session.HandleCycleAsync(["SYNTH-07", "SYNTH-08"], Support.Now, CancellationToken.None);
        Assert.Equal(["states", "jobs"], harness.Channel.Order);
        Assert.Equal([2], harness.Channel.StateBatches);

        var options = new DeviceOptions
        {
            StationId = "station-1",
            ServerBaseUrl = "https://clinic.example",
            SecretFilePath = "secret.bin",
            PollIntervalSeconds = 1
        };
        Assert.Throws<InvalidOperationException>(() => options.Validate());

        var handler = new StatusHandler(HttpStatusCode.TooManyRequests, TimeSpan.FromSeconds(42));
        using var http = new HttpClient(handler) { BaseAddress = new Uri("https://clinic.example/") };
        var channel = new DeviceChannelClient(http, RedactingLog.Capture([]));
        var busy = await Assert.ThrowsAsync<DeviceChannelBusyException>(() => channel.GetJobsAsync(CancellationToken.None));
        Assert.Equal(TimeSpan.FromSeconds(42), busy.RetryAfter);
    }

    [Fact]
    public void M7_canonical_bytes_match_the_shared_vectors()
    {
        var path = Path.Combine(AppContext.BaseDirectory, "contracts", "device-canonical-vectors.json");
        using var document = JsonDocument.Parse(File.ReadAllText(path));
        var count = 0;
        foreach (var vector in document.RootElement.GetProperty("vectors").EnumerateArray())
        {
            var name = vector.GetProperty("name").GetString();
            Assert.True(vector.GetProperty("canonical").GetString() == CanonicalJson.Text(vector.GetProperty("value")), name);
            Assert.True(vector.GetProperty("sha256").GetString() == CanonicalJson.Sha256(vector.GetProperty("value")), name);
            count++;
        }
        Assert.True(count >= 10);
        var observed = document.RootElement.GetProperty("vectors").EnumerateArray()
            .Single(item => item.GetProperty("name").GetString() == "observed_state").GetProperty("value");
        var snapshot = new DeviceSnapshot
        {
            Adapter = "simulator",
            DeviceType = "DPM8000",
            FirmwareVersion = observed.GetProperty("firmware_version").GetString()!,
            Serial = "SYNTH-07",
            PnpInstanceIdSha256 = new string('a', 64),
            Capabilities = new Dictionary<string, bool>(),
            Settings = new DeviceSettings { Authors = ["ÄRZTIN"], DefaultAuthor = "ÄRZTIN" },
            Recordings = []
        };
        Assert.Equal(CanonicalJson.Sha256(observed), snapshot.StateHash());
    }

    private sealed class StatusHandler(HttpStatusCode status, TimeSpan retryAfter) : HttpMessageHandler
    {
        protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
        {
            var response = new HttpResponseMessage(status) { Content = new StringContent("{}", Encoding.UTF8, "application/problem+json") };
            response.Headers.RetryAfter = new System.Net.Http.Headers.RetryConditionHeaderValue(retryAfter);
            return Task.FromResult(response);
        }
    }
}
