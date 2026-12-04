namespace Ploudrli.DeviceService;

public interface IDeviceAdapter
{
    IReadOnlyCollection<string> Capabilities { get; }

    Task<DeviceSnapshot> ReadStateAsync(string serial, CancellationToken cancellationToken);

    Task ApplySettingsAsync(string serial, DeviceSettings changes, CancellationToken cancellationToken);

    Task ApplyFirmwareAsync(string serial, string version, ReadOnlyMemory<byte> package, CancellationToken cancellationToken);
}

public interface IImportTransferLock
{
    bool IsOpen(string deviceType, string serial);
}

/// <summary>
/// No local view of import transfers. The import state is decided by the server: at the claim and by the
/// write permit right before every device write (H5). A real local lock can replace this later.
/// </summary>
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

    /// <summary>Asked right before each device write: lease, binding, presence and closed import (H2, H5).</summary>
    Task<WritePermit> PermitWriteAsync(string jobId, string leaseId, CancellationToken cancellationToken);

    Task<byte[]> DownloadFirmwareAsync(string packageId, int maxBytes, CancellationToken cancellationToken);
}
