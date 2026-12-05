using System.Text.Json;

namespace Ploudrli.DeviceService;

public sealed class JobHead
{
    public required string JobId { get; init; }
    public required string Kind { get; init; }
    public required string StationId { get; init; }
    public required string DeviceType { get; init; }
    public required string Serial { get; init; }
    public required string PayloadSha256 { get; init; }
    public required string ExpiresAt { get; init; }
    public required string Signature { get; init; }
}

public sealed class JobSummary
{
    public required JobHead Head { get; init; }
    public bool ImportTransferOpen { get; init; }

    public string JobId => Head.JobId;
    public string Kind => Head.Kind;
    public string StationId => Head.StationId;
    public string DeviceType => Head.DeviceType;
    public string Serial => Head.Serial;
    public string PayloadSha256 => Head.PayloadSha256;
    public string ExpiresAt => Head.ExpiresAt;
    public string Signature => Head.Signature;

    public static IReadOnlyList<JobSummary> ParseList(string json)
    {
        using var document = CanonicalJson.ParseStrict(json);
        var root = document.RootElement;
        if (root.ValueKind != JsonValueKind.Object)
            throw new SchemaException("Schema ungültig.");
        var properties = root.EnumerateObject().ToArray();
        if (properties.Length != 1 || properties[0].Name != "jobs" || properties[0].Value.ValueKind != JsonValueKind.Array)
            throw new SchemaException("Schema ungültig.");
        var jobs = new List<JobSummary>();
        foreach (var item in properties[0].Value.EnumerateArray())
            jobs.Add(Parse(item));
        return jobs;
    }

    public static JobSummary Parse(JsonElement element, bool isClaim = false)
    {
        if (element.ValueKind != JsonValueKind.Object)
            throw new SchemaException("Schema ungültig.");
        string? jobId = null, kind = null, station = null, type = null, serial = null, hash = null, expires = null, signature = null;
        bool? importOpen = null;
        foreach (var property in element.EnumerateObject())
        {
            switch (property.Name)
            {
                case "job_id": jobId = Text(property.Value); break;
                case "kind": kind = Text(property.Value); break;
                case "station_id": station = Text(property.Value); break;
                case "device_type": type = Text(property.Value); break;
                case "serial": serial = Text(property.Value); break;
                case "payload_sha256": hash = Text(property.Value); break;
                case "expires_at": expires = Text(property.Value); break;
                case "signature": signature = Text(property.Value); break;
                case "import_transfer_open":
                    if (property.Value.ValueKind is not (JsonValueKind.True or JsonValueKind.False))
                        throw new SchemaException("Schema ungültig.");
                    importOpen = property.Value.GetBoolean();
                    break;
                case "payload" or "lease_until" or "lease_id" when isClaim:
                    break;
                default:
                    throw new SchemaException("Schema ungültig.");
            }
        }
        // Without the import state the job is not trusted to be writable (H5): the field is required.
        if (!WireRules.IsToken(jobId, 80) || !WireRules.IsKind(kind) || !WireRules.IsToken(station, 80)
            || !WireRules.IsToken(type, 32) || !WireRules.IsToken(serial, 64)
            || !WireRules.IsSha256(hash) || !WireRules.IsExpiry(expires) || !WireRules.IsSha256(signature)
            || importOpen is null)
            throw new SchemaException("Schema ungültig.");
        return new JobSummary
        {
            ImportTransferOpen = importOpen.Value,
            Head = new JobHead
            {
                JobId = jobId!,
                Kind = kind!,
                StationId = station!,
                DeviceType = type!,
                Serial = serial!,
                PayloadSha256 = hash!,
                ExpiresAt = expires!,
                Signature = signature!
            }
        };
    }

    private static string Text(JsonElement element) =>
        element.ValueKind == JsonValueKind.String ? element.GetString() ?? "" : "";
}

public sealed class ClaimedJob
{
    public required JobHead Head { get; init; }
    public required string LeaseUntil { get; init; }
    public required string LeaseId { get; init; }
    public required bool ImportTransferOpen { get; init; }
    public required JsonElement Payload { get; init; }

    public static ClaimedJob Parse(string json)
    {
        using var document = CanonicalJson.ParseStrict(json);
        return Parse(document.RootElement);
    }

    internal static ClaimedJob Parse(byte[] json)
    {
        using var document = CanonicalJson.ParseStrict(json);
        return Parse(document.RootElement);
    }

    private static ClaimedJob Parse(JsonElement root)
    {
        if (root.ValueKind != JsonValueKind.Object
            || !root.TryGetProperty("payload", out var payload) || payload.ValueKind != JsonValueKind.Object
            || !root.TryGetProperty("lease_until", out var lease) || lease.ValueKind != JsonValueKind.String
            || !WireRules.IsExpiry(lease.GetString())
            || !root.TryGetProperty("lease_id", out var leaseId) || leaseId.ValueKind != JsonValueKind.String
            || !WireRules.IsToken(leaseId.GetString(), 36))
            throw new SchemaException("Schema ungültig.");
        var summary = JobSummary.Parse(root, isClaim: true);
        return new ClaimedJob
        {
            Head = summary.Head,
            LeaseUntil = lease.GetString()!,
            LeaseId = leaseId.GetString()!,
            ImportTransferOpen = summary.ImportTransferOpen,
            Payload = payload.Clone()
        };
    }

}

public sealed class DeviceRecording
{
    public required string Name { get; init; }
    public required string Sha256 { get; init; }
}

public sealed class DeviceSnapshot
{
    public required string DeviceType { get; init; }
    public required string Serial { get; init; }
    public required string FirmwareVersion { get; init; }
    public required string Adapter { get; init; }
    public required string PnpInstanceIdSha256 { get; init; }
    public required IReadOnlyDictionary<string, bool> Capabilities { get; init; }
    public required DeviceSettings Settings { get; init; }
    public required IReadOnlyList<DeviceRecording> Recordings { get; init; }

    /// <summary>observed_state_sha256 over the shared canonical bytes (M7), equal to the server for any text.</summary>
    public string StateHash()
    {
        using var stream = new MemoryStream();
        using (var writer = new Utf8JsonWriter(stream))
        {
            writer.WriteStartObject();
            writer.WriteString("adapter", Adapter);
            writer.WriteString("device_type", DeviceType);
            writer.WriteString("firmware_version", FirmwareVersion);
            writer.WriteString("serial", Serial);
            writer.WritePropertyName("settings");
            using var settings = JsonDocument.Parse(Settings.Canonical());
            settings.RootElement.WriteTo(writer);
            writer.WriteEndObject();
        }
        return CanonicalJson.Sha256Hex(CanonicalJson.Canonicalize(stream.ToArray()));
    }
}

public sealed class SettingResult
{
    public required string Key { get; init; }
    public required string Status { get; init; }
}

public sealed class JobResult
{
    public required string Outcome { get; init; }
    public required IReadOnlyList<SettingResult> Results { get; init; }
    public required string BeforeStateSha256 { get; init; }
    public required string AfterStateSha256 { get; init; }
    public required string FirmwareVersionAfter { get; init; }
    public required string Detail { get; init; }
    /// <summary>lease_id of the claim; empty only for a refusal before any claim (H2).</summary>
    public required string LeaseId { get; init; }
    /// <summary>The device as read back after this lease; null for refused and unknown (H4).</summary>
    public StateReport? AfterState { get; init; }
}

public sealed class StateReport
{
    public required string DeviceType { get; init; }
    public required string Serial { get; init; }
    public required string FirmwareVersion { get; init; }
    public required string Adapter { get; init; }
    public required string PnpInstanceIdSha256 { get; init; }
    public required IReadOnlyDictionary<string, bool> Capabilities { get; init; }
    public required string SettingsJson { get; init; }

    public static StateReport From(DeviceSnapshot snapshot) => new()
    {
        DeviceType = snapshot.DeviceType,
        Serial = snapshot.Serial,
        FirmwareVersion = snapshot.FirmwareVersion,
        Adapter = snapshot.Adapter,
        PnpInstanceIdSha256 = snapshot.PnpInstanceIdSha256,
        Capabilities = snapshot.Capabilities,
        SettingsJson = snapshot.Settings.Canonical()
    };
}
