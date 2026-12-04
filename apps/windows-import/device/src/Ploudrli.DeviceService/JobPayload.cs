using System.Text.Json;

namespace Ploudrli.DeviceService;

public sealed class ApplyPayload
{
    public required int DesiredRevision { get; init; }
    public required DeviceSettings Settings { get; init; }
    public string? EncryptionPassword { get; init; }
    public bool ImportTransferOpen { get; init; }

    public static ApplyPayload Parse(JsonElement payload) => Read(payload, static (revision, settings, password, importOpen) =>
        new ApplyPayload
        {
            DesiredRevision = revision,
            Settings = settings,
            EncryptionPassword = password,
            ImportTransferOpen = importOpen
        });

    private static ApplyPayload Read(JsonElement payload, Func<int, DeviceSettings, string?, bool, ApplyPayload> build)
    {
        int? revision = null;
        DeviceSettings? settings = null;
        string? password = null;
        var importOpen = false;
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
                case "encryption_password":
                    password = ReadPassword(property.Value);
                    break;
                case "import_transfer_open":
                    importOpen = ReadFlag(property.Value);
                    break;
                default:
                    throw new SchemaException("Schema ungültig.");
            }
        }
        if (revision is null || settings is null)
            throw new SchemaException("Schema ungültig.");
        return build(revision.Value, settings, password, importOpen);
    }

    public static int ReadRevision(JsonElement element)
    {
        if (!element.TryGetInt32(out var value) || value < 0)
            throw new SchemaException("Schema ungültig.");
        return value;
    }

    public static string ReadPassword(JsonElement element)
    {
        if (element.ValueKind != JsonValueKind.String || element.GetString() is not { Length: <= 128 } password)
            throw new SchemaException("Schema ungültig.");
        return password;
    }

    public static bool ReadFlag(JsonElement element)
    {
        if (element.ValueKind is not (JsonValueKind.True or JsonValueKind.False))
            throw new SchemaException("Schema ungültig.");
        return element.GetBoolean();
    }
}

public sealed class FirmwarePayload
{
    public const int MaxBytes = 32 * 1024 * 1024;

    public required int DesiredRevision { get; init; }
    public required string PackageId { get; init; }
    public required string Version { get; init; }
    public required string Sha256 { get; init; }
    public required int Size { get; init; }
    public required IReadOnlyList<StoredRecording> Recordings { get; init; }
    public bool ImportTransferOpen { get; init; }

    public static FirmwarePayload Parse(JsonElement payload)
    {
        int? revision = null;
        string? packageId = null, version = null, hash = null;
        int? size = null;
        IReadOnlyList<StoredRecording>? recordings = null;
        var importOpen = false;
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
                case "recordings":
                    recordings = ReadRecordings(property.Value);
                    break;
                case "import_transfer_open":
                    importOpen = ApplyPayload.ReadFlag(property.Value);
                    break;
                default:
                    throw new SchemaException("Schema ungültig.");
            }
        }
        if (revision is null || packageId is null || version is null || hash is null || size is null || recordings is null)
            throw new SchemaException("Schema ungültig.");
        return new FirmwarePayload
        {
            DesiredRevision = revision.Value,
            PackageId = packageId,
            Version = version,
            Sha256 = hash,
            Size = size.Value,
            Recordings = recordings,
            ImportTransferOpen = importOpen
        };
    }

    private static string Token(JsonElement element, int max)
    {
        if (element.ValueKind != JsonValueKind.String || !WireRules.IsToken(element.GetString(), max))
            throw new SchemaException("Schema ungültig.");
        return element.GetString()!;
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
        if (element.ValueKind != JsonValueKind.Array)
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
                        hash = Token(property.Value, 64);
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
