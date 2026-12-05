using System.Text.Json;

namespace Ploudrli.DeviceService;

/// <summary>Closed apply payload. Recording encryption can only be turned off.</summary>
public sealed class ApplyPayload
{
    public required int DesiredRevision { get; init; }
    public required DeviceSettings Settings { get; init; }

    public static ApplyPayload Parse(JsonElement payload)
    {
        if (payload.ValueKind != JsonValueKind.Object)
            throw new SchemaException("Schema ungültig.");
        int? revision = null;
        DeviceSettings? settings = null;
        foreach (var property in payload.EnumerateObject())
        {
            switch (property.Name)
            {
                case "desired_revision":
                    revision = ReadRevision(property.Value);
                    break;
                case "settings":
                    settings = DeviceSettings.Parse(property.Value);
                    break;
                default:
                    throw new SchemaException("Schema ungültig.");
            }
        }
        if (revision is null or 0 || settings is null || settings.EncryptionEnabled == true)
            throw new SchemaException("Schema ungültig.");
        return new ApplyPayload { DesiredRevision = revision.Value, Settings = settings };
    }

    public static int ReadRevision(JsonElement element)
    {
        if (!element.TryGetInt32(out var value) || value < 0)
            throw new SchemaException("Schema ungültig.");
        return value;
    }

    public static bool ReadFlag(JsonElement element)
    {
        if (element.ValueKind is not (JsonValueKind.True or JsonValueKind.False))
            throw new SchemaException("Schema ungültig.");
        return element.GetBoolean();
    }
}

/// <summary>Closed firmware payload (M7). The list of stored recordings comes fresh from the write permit (H5).</summary>
public sealed class FirmwarePayload
{
    public const int MaxBytes = 32 * 1024 * 1024;

    public required int DesiredRevision { get; init; }
    public required string PackageId { get; init; }
    public required string Version { get; init; }
    public required string Sha256 { get; init; }
    public required int Size { get; init; }

    public static FirmwarePayload Parse(JsonElement payload)
    {
        if (payload.ValueKind != JsonValueKind.Object)
            throw new SchemaException("Schema ungültig.");
        int? revision = null;
        string? packageId = null, version = null, hash = null;
        int? size = null;
        foreach (var property in payload.EnumerateObject())
        {
            switch (property.Name)
            {
                case "desired_revision":
                    revision = ApplyPayload.ReadRevision(property.Value);
                    break;
                case "package_id":
                    packageId = Token(property.Value, 80);
                    break;
                case "version":
                    version = Token(property.Value, 32);
                    break;
                case "sha256":
                    hash = Token(property.Value, 64);
                    if (!WireRules.IsSha256(hash))
                        throw new SchemaException("Schema ungültig.");
                    break;
                case "size":
                    if (!property.Value.TryGetInt32(out var bytes) || bytes is < 1 or > MaxBytes)
                        throw new SchemaException("Schema ungültig.");
                    size = bytes;
                    break;
                default:
                    throw new SchemaException("Schema ungültig.");
            }
        }
        if (revision is null || packageId is null || version is null || hash is null || size is null)
            throw new SchemaException("Schema ungültig.");
        return new FirmwarePayload
        {
            DesiredRevision = revision.Value,
            PackageId = packageId,
            Version = version,
            Sha256 = hash,
            Size = size.Value
        };
    }

    public static string Token(JsonElement element, int max)
    {
        if (element.ValueKind != JsonValueKind.String || !WireRules.IsToken(element.GetString(), max))
            throw new SchemaException("Schema ungültig.");
        return element.GetString()!;
    }
}

/// <summary>Answer of the write permit, asked right before each device write (H2, H5).</summary>
public sealed class WritePermit
{
    public const int MaxRecordings = 512;

    public required string LeaseUntil { get; init; }
    public required IReadOnlyList<StoredRecording> Recordings { get; init; }

    public static WritePermit Parse(string json)
    {
        using var document = CanonicalJson.ParseStrict(json);
        var root = document.RootElement;
        if (root.ValueKind != JsonValueKind.Object)
            throw new SchemaException("Schema ungültig.");
        string? lease = null;
        bool? importOpen = null;
        IReadOnlyList<StoredRecording> recordings = [];
        foreach (var property in root.EnumerateObject())
        {
            switch (property.Name)
            {
                case "lease_until":
                    lease = property.Value.ValueKind == JsonValueKind.String ? property.Value.GetString() : null;
                    break;
                case "import_transfer_open":
                    importOpen = ApplyPayload.ReadFlag(property.Value);
                    break;
                case "recordings":
                    recordings = ReadRecordings(property.Value);
                    break;
                default:
                    throw new SchemaException("Schema ungültig.");
            }
        }
        if (!WireRules.IsExpiry(lease) || importOpen is not false)
            throw new SchemaException("Schema ungültig.");
        return new WritePermit { LeaseUntil = lease!, Recordings = recordings };
    }

    private static string FileName(JsonElement element)
    {
        if (element.ValueKind != JsonValueKind.String || element.GetString() is not { } name
            || name.Length is < 1 or > 80 || name is "." or ".." || name.IndexOfAny(['/', '\\', ':']) >= 0
            || name.Any(char.IsControl))
            throw new SchemaException("Schema ungültig.");
        return name;
    }

    private static IReadOnlyList<StoredRecording> ReadRecordings(JsonElement element)
    {
        if (element.ValueKind != JsonValueKind.Array || element.GetArrayLength() > MaxRecordings)
            throw new SchemaException("Schema ungültig.");
        var rows = new List<StoredRecording>();
        foreach (var item in element.EnumerateArray())
        {
            if (item.ValueKind != JsonValueKind.Object)
                throw new SchemaException("Schema ungültig.");
            string? name = null, hash = null;
            bool? stored = null;
            foreach (var property in item.EnumerateObject())
            {
                switch (property.Name)
                {
                    case "name":
                        name = FileName(property.Value);
                        break;
                    case "sha256":
                        hash = FirmwarePayload.Token(property.Value, 64);
                        if (!WireRules.IsSha256(hash))
                            throw new SchemaException("Schema ungültig.");
                        break;
                    case "stored":
                        stored = ApplyPayload.ReadFlag(property.Value);
                        break;
                    default:
                        throw new SchemaException("Schema ungültig.");
                }
            }
            if (name is null || hash is null || stored is null)
                throw new SchemaException("Schema ungültig.");
            rows.Add(new StoredRecording(name, hash, stored.Value));
        }
        return rows;
    }
}

public sealed record StoredRecording(string Name, string Sha256, bool Stored);
