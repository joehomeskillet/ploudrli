namespace Ploudrli.DeviceService;

public interface IDeviceAdapter
{
    IReadOnlyCollection<string> Capabilities { get; }

    Task<DeviceSnapshot> ReadStateAsync(string serial, CancellationToken cancellationToken);

    Task ApplySettingsAsync(string serial, DeviceSettings changes, ReadOnlyMemory<char> encryptionPassword, CancellationToken cancellationToken);

    Task ApplyFirmwareAsync(string serial, string version, ReadOnlyMemory<byte> package, CancellationToken cancellationToken);
}

public interface IImportTransferLock
{
    bool IsOpen(string deviceType, string serial);
}

public sealed class ClosedImportLock : IImportTransferLock
{
    public bool IsOpen(string deviceType, string serial) => false;
}

public interface IDeviceChannel
{
    Task ReportStatesAsync(IReadOnlyList<StateReport> devices, CancellationToken cancellationToken);

    Task<IReadOnlyList<JobSummary>> GetJobsAsync(CancellationToken cancellationToken);

    Task<ClaimedJob> ClaimAsync(string jobId, string serial, string observedStateSha256, string idempotencyKey, CancellationToken cancellationToken);

    Task ReportResultAsync(string jobId, JobResult result, string idempotencyKey, CancellationToken cancellationToken);

    Task<byte[]> DownloadFirmwareAsync(string packageId, int maxBytes, CancellationToken cancellationToken);
}
