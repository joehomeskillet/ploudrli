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
    public const string LeaseId = "lease-1";

    public static StationCredential Credential() => new()
    {
        StationId = "station-1",
        JobKey = Key.ToArray()
    };

    public static DeviceAllowList Allow() => DeviceAllowList.From(
    [
        new AllowEntry { DeviceType = "DPM8000", VendorId = 4660, ProductId = 1 }
    ]);

    public static SimulatorDevice Device(DeviceSettings? settings = null, string serial = "SYNTH-07") => new()
    {
        VendorId = 4660,
        ProductId = 1,
        DeviceType = "DPM8000",
        Serial = serial,
        FirmwareVersion = "1.0.0",
        Settings = settings ?? new DeviceSettings { StandbyAfterMinutes = 5 }
    };

    public static JobSummary Job(string kind, string payloadJson, string? serial = null, string? expires = null, string? signature = null, bool importOpen = false, byte[]? key = null)
    {
        using var document = JsonDocument.Parse(payloadJson);
        var hash = CanonicalJson.Sha256(document.RootElement);
        var deviceSerial = serial ?? "SYNTH-07";
        var exp = expires ?? Expires;
        var signed = signature ?? JobSignature.Sign(key ?? Key, "job-1", kind, "station-1", "DPM8000", deviceSerial, hash, exp);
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

    public static string ClaimJson(JobSummary job, string payloadJson, string? lease = null, string? station = null, bool importOpen = false)
    {
        using var document = JsonDocument.Parse(payloadJson);
        var canonical = CanonicalJson.Text(document.RootElement);
        return "{\"device_type\":\"" + job.DeviceType
            + "\",\"expires_at\":\"" + job.ExpiresAt
            + "\",\"import_transfer_open\":" + (importOpen ? "true" : "false")
            + ",\"job_id\":\"" + job.JobId
            + "\",\"kind\":\"" + job.Kind
            + "\",\"lease_id\":\"" + LeaseId
            + "\",\"lease_until\":\"" + (lease ?? Lease)
            + "\",\"payload\":" + canonical
            + ",\"payload_sha256\":\"" + job.PayloadSha256 + "\""
            + ",\"serial\":\"" + job.Serial
            + "\",\"signature\":\"" + job.Signature
            + "\",\"station_id\":\"" + (station ?? job.StationId) + "\"}";
    }

    public static ClaimedJob Claim(JobSummary job, string payloadJson, string? lease = null) =>
        ClaimedJob.Parse(ClaimJson(job, payloadJson, lease));
}

sealed class FakeClock(DateTimeOffset now) : TimeProvider
{
    public DateTimeOffset Now { get; set; } = now;

    /// <summary>Time that passes with every reading, to model slow device writes.</summary>
    public TimeSpan Step { get; set; } = TimeSpan.Zero;

    public override DateTimeOffset GetUtcNow()
    {
        var now = Now;
        Now += Step;
        return now;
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
    public string? ClaimStation { get; set; }
    public bool ClaimImportOpen { get; set; }
    public List<ClaimedJob> Claimed { get; } = [];
    public List<string> Permits { get; } = [];
    public int PermitsAllowed { get; set; } = int.MaxValue;
    public List<StoredRecording> PermitRecordings { get; set; } = [];
    public Action? OnPermit { get; set; }
    public Action? OnDownload { get; set; }
    public int ResultFailures { get; set; }
    public List<int> StateBatches { get; } = [];

    public Task ReportStatesAsync(IReadOnlyList<StateReport> devices, CancellationToken cancellationToken)
    {
        Order.Add("states");
        StateBatches.Add(devices.Count);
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
        var claimed = ClaimedJob.Parse(Support.ClaimJson(job, PayloadJson, Lease, ClaimStation, ClaimImportOpen));
        Claimed.Add(claimed);
        return Task.FromResult(claimed);
    }

    public Task ReportResultAsync(string jobId, JobResult result, string idempotencyKey, CancellationToken cancellationToken)
    {
        if (ResultFailures > 0)
        {
            ResultFailures--;
            ResultKeys.Add(idempotencyKey);
            Results.Add(result);
            throw new DeviceChannelException("Antwort abgelehnt.");
        }
        Order.Add("result:" + result.Outcome);
        ResultKeys.Add(idempotencyKey);
        Results.Add(result);
        return Task.CompletedTask;
    }

    public Task<WritePermit> PermitWriteAsync(string jobId, string leaseId, CancellationToken cancellationToken)
    {
        Permits.Add(leaseId);
        OnPermit?.Invoke();
        if (Permits.Count > PermitsAllowed)
            throw new DeviceChannelException("Antwort abgelehnt.");
        return Task.FromResult(new WritePermit { LeaseUntil = Lease ?? Support.Lease, Recordings = PermitRecordings });
    }

    public Task<byte[]> DownloadFirmwareAsync(string packageId, int maxBytes, CancellationToken cancellationToken)
    {
        Order.Add("firmware");
        OnDownload?.Invoke();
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
    public required FakeClock Clock { get; init; }

    public static Harness Create(IImportTransferLock? lockImpl = null, DeviceSettings? settings = null)
    {
        var log = new List<string>();
        var channel = new FakeChannel();
        var adapter = new SimulatorDeviceAdapter(Support.Allow());
        var device = Support.Device(settings);
        Assert.True(adapter.Connect(device));
        var importLock = lockImpl ?? new ClosedImportLock();
        var clock = new FakeClock(Support.Now);
        var session = new DeviceSession(channel, adapter, importLock, RedactingLog.Capture(log), Support.Credential(), clock);
        return new Harness
        {
            Session = session,
            Adapter = adapter,
            Device = device,
            Channel = channel,
            Log = log,
            Lock = importLock,
            Clock = clock
        };
    }
}
