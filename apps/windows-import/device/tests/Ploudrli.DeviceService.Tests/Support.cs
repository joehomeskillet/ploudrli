using System.Text;
using System.Text.Json;
using Ploudrli.DeviceService;

namespace Ploudrli.DeviceService.Tests;

static class Support
{
    public static readonly byte[] Key = Encoding.ASCII.GetBytes(new string('x', 32));
    public static readonly DateTimeOffset Now = DateTimeOffset.Parse("2026-12-04T12:00:00Z");
    public const string Expires = "2026-12-04T12:01:00Z";
    public const string Lease = "2026-12-04T12:06:00Z";

    public static StationCredential Credential() => new()
    {
        StationId = "station-1",
        JobKey = Key.ToArray()
    };

    public static DeviceAllowList Allow() => DeviceAllowList.From(
    [
        new AllowEntry { DeviceType = "DPM8000", VendorId = 4660, ProductId = 1 }
    ]);

    public static SimulatorDevice Device(DeviceSettings? settings = null) => new()
    {
        VendorId = 4660,
        ProductId = 1,
        DeviceType = "DPM8000",
        Serial = "SYNTH-07",
        FirmwareVersion = "1.0.0",
        Settings = settings ?? new DeviceSettings { StandbyAfterMinutes = 5 }
    };

    public static JobSummary Job(string kind, string payloadJson, string? serial = null, string? expires = null, string? signature = null, bool importOpen = false)
    {
        using var document = JsonDocument.Parse(payloadJson);
        var hash = CanonicalJson.Sha256(document.RootElement);
        var deviceSerial = serial ?? "SYNTH-07";
        var exp = expires ?? Expires;
        var signed = signature ?? JobSignature.Sign(Key, "job-1", kind, "station-1", "DPM8000", deviceSerial, hash, exp);
        return new JobSummary
        {
            ImportTransferOpen = importOpen,
            Head = new JobHead
            {
                JobId = "job-1",
                Kind = kind,
                StationId = "station-1",
                DeviceType = "DPM8000",
                Serial = deviceSerial,
                PayloadSha256 = hash,
                ExpiresAt = exp,
                Signature = signed
            }
        };
    }

    public static ClaimedJob Claim(JobSummary job, string payloadJson, string? lease = null)
    {
        using var document = JsonDocument.Parse(payloadJson);
        var canonical = CanonicalJson.Text(document.RootElement);
        var json = "{\"device_type\":\"" + job.DeviceType
            + "\",\"expires_at\":\"" + job.ExpiresAt
            + "\",\"job_id\":\"" + job.JobId
            + "\",\"kind\":\"" + job.Kind
            + "\",\"lease_until\":\"" + (lease ?? Lease)
            + "\",\"payload\":" + canonical
            + ",\"payload_sha256\":\"" + job.PayloadSha256
            + "\",\"serial\":\"" + job.Serial
            + "\",\"signature\":\"" + job.Signature
            + "\",\"station_id\":\"" + job.StationId + "\"}";
        return ClaimedJob.Parse(json);
    }
}

sealed class FakeChannel : IDeviceChannel
{
    public List<string> Order { get; } = [];
    public List<string> ClaimKeys { get; } = [];
    public List<string> ResultKeys { get; } = [];
    public List<JobResult> Results { get; } = [];
    public List<JobSummary> Jobs { get; set; } = [];
    public string PayloadJson { get; set; } = "{\"desired_revision\":1}";
    public string? Lease { get; set; }
    public byte[] Firmware { get; set; } = [];

    public Task ReportStatesAsync(IReadOnlyList<StateReport> devices, CancellationToken cancellationToken)
    {
        Order.Add("states");
        return Task.CompletedTask;
    }

    public Task<IReadOnlyList<JobSummary>> GetJobsAsync(CancellationToken cancellationToken)
    {
        Order.Add("jobs");
        return Task.FromResult<IReadOnlyList<JobSummary>>(Jobs);
    }

    public Task<ClaimedJob> ClaimAsync(string jobId, string serial, string observedStateSha256, string idempotencyKey, CancellationToken cancellationToken)
    {
        Order.Add("claim");
        ClaimKeys.Add(idempotencyKey);
        var job = Jobs.Single(item => item.JobId == jobId);
        return Task.FromResult(Support.Claim(job, PayloadJson, Lease));
    }

    public Task ReportResultAsync(string jobId, JobResult result, string idempotencyKey, CancellationToken cancellationToken)
    {
        Order.Add("result:" + result.Outcome);
        ResultKeys.Add(idempotencyKey);
        Results.Add(result);
        return Task.CompletedTask;
    }

    public Task<byte[]> DownloadFirmwareAsync(string packageId, int maxBytes, CancellationToken cancellationToken)
    {
        Order.Add("firmware");
        return Task.FromResult(Firmware);
    }
}

sealed class OpenLock : IImportTransferLock
{
    public bool IsOpen(string deviceType, string serial) => true;
}

sealed class Harness
{
    public required DeviceSession Session { get; init; }
    public required SimulatorDeviceAdapter Adapter { get; init; }
    public required SimulatorDevice Device { get; init; }
    public required FakeChannel Channel { get; init; }
    public required List<string> Log { get; init; }
    public required IImportTransferLock Lock { get; init; }

    public static Harness Create(IImportTransferLock? lockImpl = null, DeviceSettings? settings = null)
    {
        var log = new List<string>();
        var channel = new FakeChannel();
        var adapter = new SimulatorDeviceAdapter(Support.Allow());
        var device = Support.Device(settings);
        Assert.True(adapter.Connect(device));
        var importLock = lockImpl ?? new ClosedImportLock();
        var session = new DeviceSession(channel, adapter, importLock, RedactingLog.Capture(log), Support.Credential());
        return new Harness
        {
            Session = session,
            Adapter = adapter,
            Device = device,
            Channel = channel,
            Log = log,
            Lock = importLock
        };
    }
}
