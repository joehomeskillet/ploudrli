using System.Text;
using System.Text.Json;

namespace Ploudrli.DeviceService;

public sealed class DeviceSettings
{
    public IReadOnlyList<string>? Authors { get; init; }
    public string? DefaultAuthor { get; init; }
    public bool? EncryptionEnabled { get; init; }
    public int? StandbyAfterMinutes { get; init; }

    public bool Has(string key) => key switch
    {
        "author_list" => Authors is not null,
        "recording_encryption" => EncryptionEnabled is not null,
        "power_saving" => StandbyAfterMinutes is not null,
        _ => false
    };

    public DeviceSettings Only(string key) => key switch
    {
        "author_list" => new DeviceSettings { Authors = Authors, DefaultAuthor = DefaultAuthor },
        "recording_encryption" => new DeviceSettings { EncryptionEnabled = EncryptionEnabled },
        "power_saving" => new DeviceSettings { StandbyAfterMinutes = StandbyAfterMinutes },
        _ => throw new SchemaException("Schema ungültig.")
    };

    public static DeviceSettings Parse(JsonElement element)
    {
        if (element.ValueKind != JsonValueKind.Object)
            throw new SchemaException("Schema ungültig.");
        IReadOnlyList<string>? authors = null;
        string? defaultAuthor = null;
        bool? encryption = null;
        int? standby = null;
        foreach (var property in element.EnumerateObject())
        {
            switch (property.Name)
            {
                case "author_list":
                    (authors, defaultAuthor) = ReadAuthors(property.Value);
                    break;
                case "recording_encryption":
                    encryption = ReadEncryption(property.Value);
                    break;
                case "power_saving":
                    standby = ReadStandby(property.Value);
                    break;
                default:
                    throw new SchemaException("Schema ungültig.");
            }
        }
        return new DeviceSettings
        {
            Authors = authors,
            DefaultAuthor = defaultAuthor,
            EncryptionEnabled = encryption,
            StandbyAfterMinutes = standby
        };
    }

    public string Canonical()
    {
        using var stream = new MemoryStream();
        using (var writer = new Utf8JsonWriter(stream))
        {
            writer.WriteStartObject();
            if (Authors is not null)
            {
                writer.WritePropertyName("author_list");
                writer.WriteStartObject();
                writer.WritePropertyName("authors");
                writer.WriteStartArray();
                foreach (var author in Authors.OrderBy(item => item, StringComparer.Ordinal))
                    writer.WriteStringValue(author);
                writer.WriteEndArray();
                writer.WriteString("default", DefaultAuthor);
                writer.WriteEndObject();
            }
            if (EncryptionEnabled is not null)
            {
                writer.WritePropertyName("recording_encryption");
                writer.WriteStartObject();
                writer.WriteBoolean("enabled", EncryptionEnabled.Value);
                writer.WriteEndObject();
            }
            if (StandbyAfterMinutes is not null)
            {
                writer.WritePropertyName("power_saving");
                writer.WriteStartObject();
                writer.WriteNumber("standby_after_minutes", StandbyAfterMinutes.Value);
                writer.WriteEndObject();
            }
            writer.WriteEndObject();
        }
        return Encoding.UTF8.GetString(stream.ToArray());
    }

    public string CanonicalKey(string key) => Has(key) ? Only(key).Canonical() : "{}";

    private static (IReadOnlyList<string> Authors, string DefaultAuthor) ReadAuthors(JsonElement element)
    {
        if (element.ValueKind != JsonValueKind.Object)
            throw new SchemaException("Schema ungültig.");
        string[]? authors = null;
        string? fallback = null;
        foreach (var property in element.EnumerateObject())
        {
            switch (property.Name)
            {
                case "authors":
                    authors = ReadAuthorCodes(property.Value);
                    break;
                case "default":
                    if (property.Value.ValueKind != JsonValueKind.String)
                        throw new SchemaException("Schema ungültig.");
                    fallback = property.Value.GetString();
                    break;
                default:
                    throw new SchemaException("Schema ungültig.");
            }
        }
        if (authors is null || string.IsNullOrEmpty(fallback) || !authors.Contains(fallback, StringComparer.Ordinal))
            throw new SchemaException("Schema ungültig.");
        return (authors, fallback);
    }

    private static string[] ReadAuthorCodes(JsonElement element)
    {
        if (element.ValueKind != JsonValueKind.Array)
            throw new SchemaException("Schema ungültig.");
        var authors = new List<string>();
        foreach (var item in element.EnumerateArray())
        {
            if (item.ValueKind != JsonValueKind.String || item.GetString() is not { } code || !IsAuthor(code))
                throw new SchemaException("Schema ungültig.");
            authors.Add(code);
        }
        if (authors.Count is < 1 or > 32 || authors.Distinct(StringComparer.Ordinal).Count() != authors.Count)
            throw new SchemaException("Schema ungültig.");
        return authors.ToArray();
    }

    private static bool ReadEncryption(JsonElement element)
    {
        if (element.ValueKind != JsonValueKind.Object)
            throw new SchemaException("Schema ungültig.");
        bool? enabled = null;
        foreach (var property in element.EnumerateObject())
        {
            if (property.Name != "enabled" || property.Value.ValueKind is not (JsonValueKind.True or JsonValueKind.False))
                throw new SchemaException("Schema ungültig.");
            enabled = property.Value.GetBoolean();
        }
        if (enabled is null)
            throw new SchemaException("Schema ungültig.");
        return enabled.Value;
    }

    private static int ReadStandby(JsonElement element)
    {
        if (element.ValueKind != JsonValueKind.Object)
            throw new SchemaException("Schema ungültig.");
        int? minutes = null;
        foreach (var property in element.EnumerateObject())
        {
            if (property.Name != "standby_after_minutes"
                || property.Value.ValueKind != JsonValueKind.Number
                || !property.Value.TryGetInt32(out var value)
                || value is < 1 or > 60)
                throw new SchemaException("Schema ungültig.");
            minutes = value;
        }
        if (minutes is null)
            throw new SchemaException("Schema ungültig.");
        return minutes.Value;
    }

    private static bool IsAuthor(string code)
    {
        if (code.Length is < 1 or > 16)
            return false;
        if (!char.IsAsciiLetterOrDigit(code[0]))
            return false;
        foreach (var ch in code)
        {
            if (!(char.IsAsciiLetterOrDigit(ch) || ch == '-') || char.IsAsciiLetter(ch) && char.IsLower(ch))
                return false;
        }
        return true;
    }
}

public static class SecretNames
{
    public static void Note(JsonElement element, IDeviceLog log)
    {
        if (element.ValueKind == JsonValueKind.Object)
        {
            foreach (var property in element.EnumerateObject())
            {
                if (property.Name is "pin" or "pin_lock" or "pin_code" or "password" or "encryption_password" or "pfx_password")
                    log.Note(property.Value.ValueKind == JsonValueKind.String ? property.Value.GetString() : property.Value.GetRawText());
                Note(property.Value, log);
            }
        }
        else if (element.ValueKind == JsonValueKind.Array)
        {
            foreach (var item in element.EnumerateArray())
                Note(item, log);
        }
    }

    public static bool ContainsPin(JsonElement element)
    {
        if (element.ValueKind == JsonValueKind.Object)
        {
            foreach (var property in element.EnumerateObject())
            {
                if (property.Name is "pin" or "pin_lock" or "pin_code")
                    return true;
                if (ContainsPin(property.Value))
                    return true;
            }
        }
        else if (element.ValueKind == JsonValueKind.Array)
        {
            foreach (var item in element.EnumerateArray())
            {
                if (ContainsPin(item))
                    return true;
            }
        }
        return false;
    }
}
