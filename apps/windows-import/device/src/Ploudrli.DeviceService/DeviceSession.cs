namespace Ploudrli.DeviceService;

public sealed class DeviceSession
{
    // A device write starts only while this much of the lease is left, read from the clock right before it (H2).
    private static readonly TimeSpan WriteMargin = TimeSpan.FromSeconds(5);
    private static readonly string[] SettingKeys = ["author_list", "recording_encryption", "power_saving"];
    private readonly IDeviceChannel _channel;
    private readonly IDeviceAdapter _adapter;
    private readonly IImportTransferLock _importLock;
    private readonly IDeviceLog _log;
    private readonly TimeProvider _clock;
    private readonly string _stationId;
    private readonly byte[] _jobKey;
    private readonly Dictionary<string, string> _keys = new(StringComparer.Ordinal);
    // A result whose report failed is sent again unchanged under the same key (M4).
    private readonly Dictionary<string, JobResult> _unsent = new(StringComparer.Ordinal);

    public DeviceSession(
        IDeviceChannel channel,
        IDeviceAdapter adapter,
        IImportTransferLock importLock,
        IDeviceLog log,
        StationCredential credential,
        TimeProvider? clock = null)
    {
        if (credential.JobKey.Length != 32)
            throw new ArgumentException("Der Auftragsschlüssel muss 32 Bytes haben.", nameof(credential));
        _channel = channel;
        _adapter = adapter;
        _importLock = importLock;
        _log = log;
        _clock = clock ?? TimeProvider.System;
        _stationId = credential.StationId;
        _jobKey = credential.JobKey.ToArray();
    }

    public Task HandleAsync(string serial, DateTimeOffset now, CancellationToken cancellationToken) =>
        HandleCycleAsync([serial], now, cancellationToken);

    /// <summary>One cycle for all connected devices: one state report and one job list (M5).</summary>
    public async Task HandleCycleAsync(IReadOnlyList<string> serials, DateTimeOffset now, CancellationToken cancellationToken)
    {
        var snapshots = new Dictionary<string, DeviceSnapshot>(StringComparer.Ordinal);
        foreach (var serial in serials)
        {
            try
            {
                snapshots[serial] = await _adapter.ReadStateAsync(serial, cancellationToken);
            }
            catch (DeviceLostException)
            {
            }
        }
        if (snapshots.Count == 0)
            return;
        await _channel.ReportStatesAsync(snapshots.Values.Select(StateReport.From).ToArray(), cancellationToken);
        var jobs = await _channel.GetJobsAsync(cancellationToken);
        var listed = jobs.Select(job => job.JobId).ToHashSet(StringComparer.Ordinal);
        foreach (var completed in _unsent.Keys.Where(id => !listed.Contains(id)).ToArray())
            _unsent.Remove(completed);
        var activeKeys = listed.SelectMany(id => new[] { id + ":claim", id + ":result" }).ToHashSet(StringComparer.Ordinal);
        foreach (var completed in _keys.Keys.Where(key => !activeKeys.Contains(key)).ToArray())
            _keys.Remove(completed);
        var stopped = new HashSet<string>(StringComparer.Ordinal);
        foreach (var job in jobs.OrderBy(item => Rank(item.Kind)).ThenBy(item => item.JobId, StringComparer.Ordinal))
        {
            if (stopped.Contains(job.Serial) || !snapshots.TryGetValue(job.Serial, out var snapshot) || !SameDevice(snapshot, job))
                continue;
            var outcome = await ExecuteAsync(snapshot, job, now, cancellationToken);
            if (outcome is JobOutcomes.Failed or JobOutcomes.Unknown or JobOutcomes.PartiallyApplied)
            {
                stopped.Add(job.Serial);
                continue;
            }
            try
            {
                snapshots[job.Serial] = await _adapter.ReadStateAsync(job.Serial, cancellationToken);
            }
            catch (DeviceLostException)
            {
                stopped.Add(job.Serial);
            }
        }
    }

    public async Task<string> ExecuteAsync(DeviceSnapshot snapshot, JobSummary job, DateTimeOffset now, CancellationToken cancellationToken)
    {
        if (_unsent.TryGetValue(job.JobId, out var unsent))
            return await Send(job, unsent, cancellationToken);
        if (!SameDevice(snapshot, job))
            return await Refuse(job, snapshot, "", "Falsches Gerät.", cancellationToken);
        if (!WireRules.IsToken(job.JobId, 80) || !WireRules.IsKind(job.Kind))
            return await Refuse(job, snapshot, "", "Auftrag passt nicht zum Schema.", cancellationToken);
        if (!string.Equals(job.StationId, _stationId, StringComparison.Ordinal))
            return await Refuse(job, snapshot, "", "Falscher Arbeitsplatz.", cancellationToken);
        if (!JobSignature.ExpiresInFuture(job.ExpiresAt, now))
            return await Refuse(job, snapshot, "", "Auftrag abgelaufen.", cancellationToken);
        if (!JobSignature.Verify(_jobKey, job.Head, _stationId, now))
            return await Refuse(job, snapshot, "", "Signatur ungültig.", cancellationToken);
        if (job.Kind != JobKinds.ReadState && _importLock.IsOpen(job.DeviceType, job.Serial))
            return await Refuse(job, snapshot, "", "Die Übertragung der Aufnahmen läuft noch.", cancellationToken);
        // The server reports an open or unknown import: wait without a result, so the job is not failed (H3, H5).
        if (job.Kind != JobKinds.ReadState && job.ImportTransferOpen)
            return JobOutcomes.Deferred;

        ClaimedJob claimed;
        try
        {
            claimed = await _channel.ClaimAsync(job.JobId, snapshot.Serial, snapshot.StateHash(), KeyFor(job.JobId, "claim"), cancellationToken);
        }
        catch (SchemaException)
        {
            return await Refuse(job, snapshot, "", "Auftrag passt nicht zum Schema.", cancellationToken);
        }
        return await RunClaimedAsync(snapshot, job, claimed, cancellationToken);
    }

    private async Task<string> RunClaimedAsync(DeviceSnapshot snapshot, JobSummary job, ClaimedJob claimed, CancellationToken cancellationToken)
    {
        var lease = claimed.LeaseId;
        if (!SameHead(job.Head, claimed.Head)
            || !string.Equals(CanonicalJson.Sha256(claimed.Payload), job.PayloadSha256, StringComparison.OrdinalIgnoreCase))
            return await Refuse(job, snapshot, lease, "Auftrag passt nicht zum Schema.", cancellationToken);
        if (SecretNames.ContainsPin(claimed.Payload))
            return await Refuse(job, snapshot, lease, "Eine PIN wird nicht verwendet.", cancellationToken);
        if (job.Kind != JobKinds.ReadState && claimed.ImportTransferOpen)
            return await Refuse(job, snapshot, lease, "Die Übertragung der Aufnahmen läuft noch.", cancellationToken);
        if (!LeaseLeft(claimed.LeaseUntil))
            return await Refuse(job, snapshot, lease, "Die Reservierung ist abgelaufen.", cancellationToken);
        return job.Kind switch
        {
            JobKinds.ReadState => await ReadAsync(snapshot, job, claimed, cancellationToken),
            JobKinds.ApplySettings => await ApplyAsync(snapshot, job, claimed, cancellationToken),
            _ => await FirmwareAsync(snapshot, job, claimed, cancellationToken)
        };
    }

    /// <summary>A read_state job reads the device again after its claim: the read-back is fresh evidence (H4).</summary>
    private async Task<string> ReadAsync(DeviceSnapshot before, JobSummary job, ClaimedJob claimed, CancellationToken cancellationToken)
    {
        var lease = claimed.LeaseId;
        var fields = claimed.Payload.EnumerateObject().ToArray();
        if (fields.Length != 3 || fields.Any(field => field.Value.ValueKind != System.Text.Json.JsonValueKind.Null
            || field.Name is not ("desired_revision" or "firmware_package_id" or "settings")))
            return await Refuse(job, before, lease, "Auftrag passt nicht zum Schema.", cancellationToken);
        DeviceSnapshot read;
        try
        {
            read = await _adapter.ReadStateAsync(before.Serial, cancellationToken);
        }
        catch (DeviceLostException)
        {
            return await Refuse(job, before, lease, "Gerät nicht mehr verbunden.", cancellationToken);
        }
        return await Finish(job, lease, read, read, JobOutcomes.Unchanged, [], "Gelesen.", cancellationToken);
    }

    private async Task<string> ApplyAsync(DeviceSnapshot before, JobSummary job, ClaimedJob claimed, CancellationToken cancellationToken)
    {
        var lease = claimed.LeaseId;
        ApplyPayload payload;
        try
        {
            payload = ApplyPayload.Parse(claimed.Payload);
        }
        catch (SchemaException)
        {
            return await Refuse(job, before, lease, "Auftrag passt nicht zum Schema.", cancellationToken);
        }
        var results = new List<SettingResult>();
        var wrote = false;
        string? abort = null;
        var current = before;
        foreach (var key in SettingKeys)
        {
            if (!payload.Settings.Has(key))
                continue;
            if (!Supported(current, key))
            {
                results.Add(Row(key, "unsupported"));
                continue;
            }
            if (payload.Settings.CanonicalKey(key) == current.Settings.CanonicalKey(key))
            {
                results.Add(Row(key, "unchanged"));
                continue;
            }
            if (!await MayWrite(job, claimed, cancellationToken))
            {
                abort = wrote ? JobOutcomes.PartiallyApplied : JobOutcomes.Refused;
                if (wrote)
                    results.Add(Row(key, "failed"));
                break;
            }
            try
            {
                await _adapter.ApplySettingsAsync(current.Serial, payload.Settings.Only(key), cancellationToken);
            }
            catch (DeviceLostException)
            {
                abort = JobOutcomes.Unknown;
                break;
            }
            catch (ApplyFailedException)
            {
                (abort, current) = await AfterFailure(current, wrote, cancellationToken);
                results.Add(Row(key, "failed"));
                break;
            }
            DeviceSnapshot read;
            try
            {
                read = await _adapter.ReadStateAsync(current.Serial, cancellationToken);
            }
            catch (DeviceLostException)
            {
                abort = JobOutcomes.Unknown;
                break;
            }
            if (read.Settings.CanonicalKey(key) != payload.Settings.CanonicalKey(key))
            {
                abort = wrote || !Unchanged(read, current) ? JobOutcomes.PartiallyApplied : JobOutcomes.Failed;
                current = read;
                results.Add(Row(key, "failed"));
                break;
            }
            wrote = true;
            current = read;
            results.Add(Row(key, "applied"));
        }

        return abort switch
        {
            JobOutcomes.Unknown => await Finish(job, lease, before, null, JobOutcomes.Unknown, results, "Gerät während des Schreibens verloren.", cancellationToken),
            JobOutcomes.Failed => await Finish(job, lease, before, current, JobOutcomes.Failed, results, "Schreiben fehlgeschlagen.", cancellationToken),
            JobOutcomes.PartiallyApplied => await Finish(job, lease, before, current, JobOutcomes.PartiallyApplied, results, "Übertragung unterbrochen.", cancellationToken),
            JobOutcomes.Refused => await Refuse(job, before, lease, "Schreiben im Moment nicht erlaubt.", cancellationToken),
            _ when results.Any(row => row.Status == "unsupported") => await Finish(job, lease, before, current, JobOutcomes.PartiallyApplied, results, "Einzelne Werte kann dieses Gerät nicht.", cancellationToken),
            _ when results.Any(row => row.Status == "applied") => await Finish(job, lease, before, current, JobOutcomes.Applied, results, "Übertragen.", cancellationToken),
            _ => await Finish(job, lease, before, current, JobOutcomes.Unchanged, results, "Das Gerät entsprach schon der Vorgabe.", cancellationToken)
        };
    }

    private async Task<string> FirmwareAsync(DeviceSnapshot before, JobSummary job, ClaimedJob claimed, CancellationToken cancellationToken)
    {
        var lease = claimed.LeaseId;
        FirmwarePayload payload;
        try
        {
            payload = FirmwarePayload.Parse(claimed.Payload);
        }
        catch (SchemaException)
        {
            return await Refuse(job, before, lease, "Auftrag passt nicht zum Schema.", cancellationToken);
        }
        if (string.Equals(before.FirmwareVersion, payload.Version, StringComparison.Ordinal))
            return await Finish(job, lease, before, before, JobOutcomes.Unchanged, [FirmwareRow("unchanged")], "Das Gerät entsprach schon der Vorgabe.", cancellationToken);
        var check = await FirmwareMayWrite(job, claimed, before, cancellationToken);
        if (check is not null)
            return await Refuse(job, before, lease, check, cancellationToken);
        byte[] package;
        try
        {
            package = await _channel.DownloadFirmwareAsync(payload.PackageId, payload.Size, cancellationToken);
        }
        catch (FirmwareRejectedException)
        {
            return await Refuse(job, before, lease, "Die Gerätesoftware-Datei ist beschädigt.", cancellationToken);
        }
        if (package.Length != payload.Size || !string.Equals(CanonicalJson.Sha256Hex(package), payload.Sha256, StringComparison.OrdinalIgnoreCase))
            return await Refuse(job, before, lease, "Die Gerätesoftware-Datei ist beschädigt.", cancellationToken);
        DeviceSnapshot current;
        try
        {
            current = await _adapter.ReadStateAsync(before.Serial, cancellationToken);
        }
        catch (DeviceLostException)
        {
            return await Refuse(job, before, lease, "Gerät nicht mehr verbunden.", cancellationToken);
        }
        if (!SameDevice(current, job) || current.PnpInstanceIdSha256 != before.PnpInstanceIdSha256
            || current.StateHash() != before.StateHash())
            return await Refuse(job, before, lease, "Der Gerätezustand hat sich geändert.", cancellationToken);
        // The download takes time: use the current lease, import status and list of recordings.
        check = await FirmwareMayWrite(job, claimed, current, cancellationToken);
        if (check is not null)
            return await Refuse(job, before, lease, check, cancellationToken);
        try
        {
            await _adapter.ApplyFirmwareAsync(before.Serial, payload.Version, package, cancellationToken);
        }
        catch (DeviceLostException)
        {
            return await Finish(job, lease, before, null, JobOutcomes.Unknown, [FirmwareRow("failed")], "Gerät während des Schreibens verloren.", cancellationToken);
        }
        catch (ApplyFailedException)
        {
            var (outcome, after) = await AfterFailure(before, false, cancellationToken);
            var detail = outcome == JobOutcomes.Failed ? "Schreiben fehlgeschlagen." : "Gerät während des Schreibens verloren.";
            return await Finish(job, lease, before, after, outcome, [FirmwareRow("failed")], detail, cancellationToken);
        }
        try
        {
            // The read-back after the update carries the settings the device has now (H4).
            var read = await _adapter.ReadStateAsync(before.Serial, cancellationToken);
            if (!string.Equals(read.FirmwareVersion, payload.Version, StringComparison.Ordinal))
            {
                var same = string.Equals(read.FirmwareVersion, before.FirmwareVersion, StringComparison.Ordinal) && Unchanged(read, before);
                return same
                    ? await Finish(job, lease, before, read, JobOutcomes.Failed, [FirmwareRow("failed")], "Schreiben fehlgeschlagen.", cancellationToken)
                    : await Finish(job, lease, before, read, JobOutcomes.PartiallyApplied, [FirmwareRow("failed")], "Übertragung unterbrochen.", cancellationToken);
            }
            return await Finish(job, lease, before, read, JobOutcomes.Applied, [FirmwareRow("applied")], "Übertragen.", cancellationToken);
        }
        catch (DeviceLostException)
        {
            return await Finish(job, lease, before, null, JobOutcomes.Unknown, [FirmwareRow("failed")], "Gerät während des Schreibens verloren.", cancellationToken);
        }
    }

    private async Task<string?> FirmwareMayWrite(JobSummary job, ClaimedJob claimed, DeviceSnapshot before, CancellationToken cancellationToken)
    {
        var permit = await Permit(job, claimed, cancellationToken);
        if (permit is null)
            return "Schreiben im Moment nicht erlaubt.";
        foreach (var recording in before.Recordings)
        {
            var stored = permit.Recordings.Any(item => item.Stored
                && string.Equals(item.Name, recording.Name, StringComparison.Ordinal)
                && string.Equals(item.Sha256, recording.Sha256, StringComparison.OrdinalIgnoreCase));
            if (!stored)
                return "Eine Aufnahme ist noch nicht in Ploudrli.";
        }
        return null;
    }

    private async Task<bool> MayWrite(JobSummary job, ClaimedJob claimed, CancellationToken cancellationToken) =>
        await Permit(job, claimed, cancellationToken) is not null;

    /// <summary>Current time against the lease, then the server permit; any doubt means no write.</summary>
    private async Task<WritePermit?> Permit(JobSummary job, ClaimedJob claimed, CancellationToken cancellationToken)
    {
        if (!LeaseLeft(claimed.LeaseUntil) || _importLock.IsOpen(job.DeviceType, job.Serial))
            return null;
        try
        {
            var permit = await _channel.PermitWriteAsync(job.JobId, claimed.LeaseId, cancellationToken);
            var now = _clock.GetUtcNow() + WriteMargin;
            return JobSignature.ExpiresInFuture(claimed.LeaseUntil, now) && JobSignature.ExpiresInFuture(permit.LeaseUntil, now)
                && !_importLock.IsOpen(job.DeviceType, job.Serial) ? permit : null;
        }
        catch (Exception ex) when (ex is DeviceChannelException or DeviceChannelBusyException or SchemaException or HttpRequestException)
        {
            return null;
        }
    }

    private bool LeaseLeft(string leaseUntil) => JobSignature.ExpiresInFuture(leaseUntil, _clock.GetUtcNow() + WriteMargin);

    private async Task<(string Outcome, DeviceSnapshot After)> AfterFailure(DeviceSnapshot current, bool wroteBefore, CancellationToken cancellationToken)
    {
        try
        {
            var read = await _adapter.ReadStateAsync(current.Serial, cancellationToken);
            if (Unchanged(read, current) && string.Equals(read.FirmwareVersion, current.FirmwareVersion, StringComparison.Ordinal))
                return (wroteBefore ? JobOutcomes.PartiallyApplied : JobOutcomes.Failed, read);
            return (JobOutcomes.PartiallyApplied, read);
        }
        catch (DeviceLostException)
        {
            return (JobOutcomes.Unknown, current);
        }
    }

    private static bool Unchanged(DeviceSnapshot read, DeviceSnapshot reference) =>
        read.Settings.Canonical() == reference.Settings.Canonical();

    private Task<string> Refuse(JobSummary job, DeviceSnapshot snapshot, string lease, string detail, CancellationToken cancellationToken)
    {
        if (lease.Length != 0)
            return Finish(job, lease, snapshot, null, JobOutcomes.Refused, [], detail, cancellationToken);
        _log.Info(detail);
        return Task.FromResult(JobOutcomes.Refused);
    }

    private async Task<string> Finish(
        JobSummary job,
        string lease,
        DeviceSnapshot before,
        DeviceSnapshot? after,
        string outcome,
        IReadOnlyList<SettingResult> results,
        string detail,
        CancellationToken cancellationToken)
    {
        var known = outcome is not (JobOutcomes.Refused or JobOutcomes.Unknown) ? after : null;
        var result = new JobResult
        {
            Outcome = outcome,
            Results = results,
            BeforeStateSha256 = before.StateHash(),
            AfterStateSha256 = known is null ? "" : known.StateHash(),
            AfterState = known is null ? null : StateReport.From(known),
            FirmwareVersionAfter = known?.FirmwareVersion ?? "",
            Detail = LogText.Clean(detail, 240),
            LeaseId = lease
        };
        return await Send(job, result, cancellationToken);
    }

    private async Task<string> Send(JobSummary job, JobResult result, CancellationToken cancellationToken)
    {
        _unsent[job.JobId] = result;
        await _channel.ReportResultAsync(job.JobId, result, KeyFor(job.JobId, "result"), cancellationToken);
        _unsent.Remove(job.JobId);
        _log.Info("job " + job.JobId + " " + result.Outcome);
        return result.Outcome;
    }

    private string KeyFor(string jobId, string operation)
    {
        var id = jobId + ":" + operation;
        if (!_keys.TryGetValue(id, out var key))
        {
            key = Guid.NewGuid().ToString("D");
            _keys[id] = key;
        }
        return key;
    }

    private static bool SameDevice(DeviceSnapshot snapshot, JobSummary job) =>
        string.Equals(snapshot.Serial, job.Serial, StringComparison.Ordinal)
        && string.Equals(snapshot.DeviceType, job.DeviceType, StringComparison.Ordinal);

    private static bool SameHead(JobHead left, JobHead right) =>
        string.Equals(left.JobId, right.JobId, StringComparison.Ordinal)
        && string.Equals(left.Kind, right.Kind, StringComparison.Ordinal)
        && string.Equals(left.StationId, right.StationId, StringComparison.Ordinal)
        && string.Equals(left.DeviceType, right.DeviceType, StringComparison.Ordinal)
        && string.Equals(left.Serial, right.Serial, StringComparison.Ordinal)
        && string.Equals(left.PayloadSha256, right.PayloadSha256, StringComparison.OrdinalIgnoreCase)
        && string.Equals(left.ExpiresAt, right.ExpiresAt, StringComparison.Ordinal)
        && string.Equals(left.Signature, right.Signature, StringComparison.OrdinalIgnoreCase);

    private static bool Supported(DeviceSnapshot snapshot, string key) =>
        snapshot.Capabilities.TryGetValue(key, out var enabled) && enabled;

    private static int Rank(string kind) => kind switch
    {
        JobKinds.ReadState => 0,
        JobKinds.UpdateFirmware => 1,
        JobKinds.ApplySettings => 2,
        _ => 9
    };

    private static SettingResult Row(string key, string status) => new() { Key = key, Status = status };

    private static SettingResult FirmwareRow(string status) => Row("firmware", status);
}
