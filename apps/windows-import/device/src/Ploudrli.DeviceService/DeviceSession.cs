namespace Ploudrli.DeviceService;

public sealed class DeviceSession
{
    private readonly IDeviceChannel _channel;
    private readonly IDeviceAdapter _adapter;
    private readonly IImportTransferLock _importLock;
    private readonly IDeviceLog _log;
    private readonly string _stationId;
    private readonly byte[] _jobKey;
    private readonly Dictionary<string, string> _keys = new(StringComparer.Ordinal);

    public DeviceSession(
        IDeviceChannel channel,
        IDeviceAdapter adapter,
        IImportTransferLock importLock,
        IDeviceLog log,
        StationCredential credential)
    {
        if (credential.JobKey.Length != 32)
            throw new ArgumentException("Der Auftragsschlüssel muss 32 Bytes haben.", nameof(credential));
        _channel = channel;
        _adapter = adapter;
        _importLock = importLock;
        _log = log;
        _stationId = credential.StationId;
        _jobKey = credential.JobKey.ToArray();
    }

    public async Task HandleAsync(string serial, DateTimeOffset now, CancellationToken cancellationToken)
    {
        var snapshot = await _adapter.ReadStateAsync(serial, cancellationToken);
        await _channel.ReportStatesAsync([StateReport.From(snapshot)], cancellationToken);
        var jobs = await _channel.GetJobsAsync(cancellationToken);
        foreach (var job in jobs.OrderBy(item => Rank(item.Kind)).ThenBy(item => item.JobId, StringComparer.Ordinal))
        {
            if (!SameDevice(snapshot, job))
                continue;
            var outcome = await ExecuteAsync(snapshot, job, now, cancellationToken);
            if (outcome is JobOutcomes.Failed or JobOutcomes.Unknown)
                break;
            try
            {
                snapshot = await _adapter.ReadStateAsync(serial, cancellationToken);
            }
            catch (DeviceLostException)
            {
                break;
            }
        }
    }

    public async Task<string> ExecuteAsync(DeviceSnapshot snapshot, JobSummary job, DateTimeOffset now, CancellationToken cancellationToken)
    {
        if (!SameDevice(snapshot, job))
            return await Refuse(job, snapshot, "Falsches Gerät.", cancellationToken);
        if (!WireRules.IsToken(job.JobId, 80) || !WireRules.IsKind(job.Kind))
            return await Refuse(job, snapshot, "Auftrag passt nicht zum Schema.", cancellationToken);
        if (!string.Equals(job.StationId, _stationId, StringComparison.Ordinal))
            return await Refuse(job, snapshot, "Falscher Arbeitsplatz.", cancellationToken);
        if (!JobSignature.ExpiresInFuture(job.ExpiresAt, now))
            return await Refuse(job, snapshot, "Auftrag abgelaufen.", cancellationToken);
        if (!JobSignature.Verify(_jobKey, job.Head, _stationId, now))
            return await Refuse(job, snapshot, "Signatur ungültig.", cancellationToken);
        if (job.Kind != JobKinds.ReadState && (job.ImportTransferOpen || _importLock.IsOpen(job.DeviceType, job.Serial)))
            return await Refuse(job, snapshot, "Die Übertragung der Aufnahmen läuft noch.", cancellationToken);

        ClaimedJob claimed;
        try
        {
            claimed = await _channel.ClaimAsync(job.JobId, snapshot.Serial, snapshot.StateHash(), KeyFor(job.JobId, "claim"), cancellationToken);
        }
        catch (SchemaException)
        {
            return await Refuse(job, snapshot, "Auftrag passt nicht zum Schema.", cancellationToken);
        }
        SecretNames.Note(claimed.Payload, _log);
        if (!SameHead(job.Head, claimed.Head)
            || !string.Equals(CanonicalJson.Sha256(claimed.Payload), job.PayloadSha256, StringComparison.OrdinalIgnoreCase))
            return await Refuse(job, snapshot, "Auftrag passt nicht zum Schema.", cancellationToken);
        if (SecretNames.ContainsPin(claimed.Payload))
            return await Refuse(job, snapshot, "Eine PIN wird nicht verwendet.", cancellationToken);
        if (!JobSignature.ExpiresInFuture(claimed.LeaseUntil, now))
            return await Refuse(job, snapshot, "Die Reservierung ist abgelaufen.", cancellationToken);

        return job.Kind switch
        {
            JobKinds.ReadState => await Finish(job, snapshot, snapshot, JobOutcomes.Unchanged, [], "Gelesen.", cancellationToken),
            JobKinds.ApplySettings => await ApplyAsync(snapshot, job, claimed, now, cancellationToken),
            _ => await FirmwareAsync(snapshot, job, claimed, cancellationToken)
        };
    }

    private async Task<string> ApplyAsync(DeviceSnapshot before, JobSummary job, ClaimedJob claimed, DateTimeOffset now, CancellationToken cancellationToken)
    {
        ApplyPayload payload;
        try
        {
            payload = ApplyPayload.Parse(claimed.Payload);
        }
        catch (SchemaException)
        {
            return await Refuse(job, before, "Auftrag passt nicht zum Schema.", cancellationToken);
        }
        if (payload.ImportTransferOpen)
            return await Refuse(job, before, "Die Übertragung der Aufnahmen läuft noch.", cancellationToken);
        var password = payload.EncryptionPassword ?? "";
        _log.Note(password);
        var turningOn = payload.Settings.EncryptionEnabled == true && before.Settings.EncryptionEnabled != true;
        if (turningOn && password.Length is < 8 or > 128)
            return await Refuse(job, before, "Das Kennwort für die Verschlüsselung fehlt.", cancellationToken);

        var chars = password.ToCharArray();
        var results = new List<SettingResult>();
        var wrote = false;
        string? abort = null;
        var current = before;
        try
        {
            foreach (var key in new[] { "author_list", "recording_encryption", "power_saving" })
            {
                if (!payload.Settings.Has(key))
                    continue;
                if (!Supported(current, key))
                {
                    results.Add(new SettingResult { Key = key, Status = "unsupported" });
                    continue;
                }
                if (payload.Settings.CanonicalKey(key) == current.Settings.CanonicalKey(key))
                {
                    results.Add(new SettingResult { Key = key, Status = "unchanged" });
                    continue;
                }
                if (!JobSignature.ExpiresInFuture(claimed.LeaseUntil, now))
                {
                    abort = wrote ? JobOutcomes.Unknown : JobOutcomes.Refused;
                    break;
                }
                var secret = key == "recording_encryption" ? chars.AsMemory() : ReadOnlyMemory<char>.Empty;
                try
                {
                    await _adapter.ApplySettingsAsync(current.Serial, payload.Settings.Only(key), secret, cancellationToken);
                    wrote = true;
                }
                catch (DeviceLostException)
                {
                    abort = JobOutcomes.Unknown;
                    break;
                }
                catch (ApplyFailedException)
                {
                    abort = await FailureOutcome(before, cancellationToken);
                    break;
                }
                try
                {
                    var read = await _adapter.ReadStateAsync(current.Serial, cancellationToken);
                    if (read.Settings.CanonicalKey(key) != payload.Settings.CanonicalKey(key))
                    {
                        abort = read.Settings.Canonical() == before.Settings.Canonical() ? JobOutcomes.Failed : JobOutcomes.Unknown;
                        break;
                    }
                    current = read;
                    results.Add(new SettingResult { Key = key, Status = "applied" });
                }
                catch (DeviceLostException)
                {
                    abort = JobOutcomes.Unknown;
                    break;
                }
            }
        }
        finally
        {
            Array.Clear(chars);
        }

        if (abort == JobOutcomes.Unknown)
            return await Finish(job, before, null, JobOutcomes.Unknown, results, "Gerät während des Schreibens verloren.", cancellationToken);
        if (abort == JobOutcomes.Failed)
            return await Finish(job, before, current, JobOutcomes.Failed, results, "Schreiben fehlgeschlagen.", cancellationToken);
        if (abort == JobOutcomes.Refused)
            return await Finish(job, before, before, JobOutcomes.Refused, results, "Die Reservierung ist abgelaufen.", cancellationToken);
        if (results.Any(row => row.Status == "unsupported"))
            return await Finish(job, before, current, JobOutcomes.PartiallyApplied, results, "Einzelne Werte kann dieses Gerät nicht.", cancellationToken);
        if (results.Any(row => row.Status == "applied"))
            return await Finish(job, before, current, JobOutcomes.Applied, results, "Übertragen.", cancellationToken);
        return await Finish(job, before, current, JobOutcomes.Unchanged, results, "Das Gerät entsprach schon der Vorgabe.", cancellationToken);
    }

    private async Task<string> FirmwareAsync(DeviceSnapshot before, JobSummary job, ClaimedJob claimed, CancellationToken cancellationToken)
    {
        FirmwarePayload payload;
        try
        {
            payload = FirmwarePayload.Parse(claimed.Payload);
        }
        catch (SchemaException)
        {
            return await Refuse(job, before, "Auftrag passt nicht zum Schema.", cancellationToken);
        }
        if (payload.ImportTransferOpen)
            return await Refuse(job, before, "Die Übertragung der Aufnahmen läuft noch.", cancellationToken);
        if (string.Equals(before.FirmwareVersion, payload.Version, StringComparison.Ordinal))
            return await Finish(job, before, before, JobOutcomes.Unchanged, [FirmwareRow("unchanged")], "Das Gerät entsprach schon der Vorgabe.", cancellationToken);
        foreach (var recording in before.Recordings)
        {
            var stored = payload.Recordings.Any(item => item.Stored
                && string.Equals(item.Name, recording.Name, StringComparison.Ordinal)
                && string.Equals(item.Sha256, recording.Sha256, StringComparison.OrdinalIgnoreCase));
            if (!stored)
                return await Refuse(job, before, "Eine Aufnahme ist noch nicht in Ploudrli.", cancellationToken);
        }
        byte[] package;
        try
        {
            package = await _channel.DownloadFirmwareAsync(payload.PackageId, payload.Size, cancellationToken);
        }
        catch (FirmwareRejectedException)
        {
            return await Refuse(job, before, "Die Gerätesoftware-Datei ist beschädigt.", cancellationToken);
        }
        if (package.Length != payload.Size || !string.Equals(CanonicalJson.Sha256Hex(package), payload.Sha256, StringComparison.OrdinalIgnoreCase))
            return await Refuse(job, before, "Die Gerätesoftware-Datei ist beschädigt.", cancellationToken);
        try
        {
            await _adapter.ApplyFirmwareAsync(before.Serial, payload.Version, package, cancellationToken);
        }
        catch (DeviceLostException)
        {
            return await Finish(job, before, null, JobOutcomes.Unknown, [FirmwareRow("failed")], "Gerät während des Schreibens verloren.", cancellationToken);
        }
        catch (ApplyFailedException)
        {
            var outcome = await FailureOutcome(before, cancellationToken);
            var after = outcome == JobOutcomes.Failed ? before : null;
            var detail = outcome == JobOutcomes.Failed ? "Schreiben fehlgeschlagen." : "Gerät während des Schreibens verloren.";
            return await Finish(job, before, after, outcome, [FirmwareRow("failed")], detail, cancellationToken);
        }
        try
        {
            var read = await _adapter.ReadStateAsync(before.Serial, cancellationToken);
            if (!string.Equals(read.FirmwareVersion, payload.Version, StringComparison.Ordinal))
            {
                var outcome = string.Equals(read.FirmwareVersion, before.FirmwareVersion, StringComparison.Ordinal)
                    ? JobOutcomes.Failed
                    : JobOutcomes.Unknown;
                var detail = outcome == JobOutcomes.Failed ? "Schreiben fehlgeschlagen." : "Gerät während des Schreibens verloren.";
                return await Finish(job, before, read, outcome, [FirmwareRow("failed")], detail, cancellationToken);
            }
            return await Finish(job, before, read, JobOutcomes.Applied, [FirmwareRow("applied")], "Übertragen.", cancellationToken);
        }
        catch (DeviceLostException)
        {
            return await Finish(job, before, null, JobOutcomes.Unknown, [FirmwareRow("failed")], "Gerät während des Schreibens verloren.", cancellationToken);
        }
    }

    private async Task<string> FailureOutcome(DeviceSnapshot before, CancellationToken cancellationToken)
    {
        try
        {
            var read = await _adapter.ReadStateAsync(before.Serial, cancellationToken);
            return read.Settings.Canonical() == before.Settings.Canonical()
                && string.Equals(read.FirmwareVersion, before.FirmwareVersion, StringComparison.Ordinal)
                ? JobOutcomes.Failed
                : JobOutcomes.Unknown;
        }
        catch (DeviceLostException)
        {
            return JobOutcomes.Unknown;
        }
    }

    private async Task<string> Refuse(JobSummary job, DeviceSnapshot snapshot, string detail, CancellationToken cancellationToken) =>
        await Finish(job, snapshot, snapshot, JobOutcomes.Refused, [], detail, cancellationToken);

    private async Task<string> Finish(
        JobSummary job,
        DeviceSnapshot before,
        DeviceSnapshot? after,
        string outcome,
        IReadOnlyList<SettingResult> results,
        string detail,
        CancellationToken cancellationToken)
    {
        var result = new JobResult
        {
            Outcome = outcome,
            Results = results,
            BeforeStateSha256 = before.StateHash(),
            AfterStateSha256 = after is null ? "" : after.StateHash(),
            FirmwareVersionAfter = after?.FirmwareVersion ?? "",
            Detail = LogText.Clean(detail, 240)
        };
        await _channel.ReportResultAsync(job.JobId, result, KeyFor(job.JobId, "result"), cancellationToken);
        _log.Info("job " + job.JobId + " " + outcome);
        return outcome;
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

    private static SettingResult FirmwareRow(string status) => new() { Key = "firmware", Status = status };
}
