using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace Ploudrli.DeviceService;

public static class CanonicalJson
{
    public const int MaxDocumentBytes = 256 * 1024;

    public static JsonDocument ParseStrict(string json)
    {
        var utf8 = Encoding.UTF8.GetBytes(json);
        if (utf8.Length > MaxDocumentBytes)
            throw new SchemaException("Dokument ist zu gross.");
        return ParseStrict(utf8);
    }

    public static JsonDocument ParseStrict(ReadOnlySpan<byte> utf8)
    {
        if (utf8.Length > MaxDocumentBytes)
            throw new SchemaException("Dokument ist zu gross.");
        var reader = new Utf8JsonReader(utf8, new JsonReaderOptions
        {
            CommentHandling = JsonCommentHandling.Disallow,
            AllowTrailingCommas = false,
            MaxDepth = 8
        });
        var sets = new Stack<HashSet<string>>();
        while (reader.Read())
        {
            switch (reader.TokenType)
            {
                case JsonTokenType.StartObject:
                    sets.Push(new HashSet<string>(StringComparer.Ordinal));
                    break;
                case JsonTokenType.EndObject:
                    if (sets.Count == 0)
                        throw new SchemaException("Schema ungültig.");
                    sets.Pop();
                    break;
                case JsonTokenType.PropertyName:
                    if (sets.Count == 0 || !sets.Peek().Add(reader.GetString() ?? ""))
                        throw new SchemaException("Doppelter Schluessel.");
                    break;
            }
        }
        if (sets.Count != 0)
            throw new SchemaException("Schema ungültig.");
        try
        {
            return JsonDocument.Parse(utf8.ToArray());
        }
        catch (JsonException)
        {
            throw new SchemaException("Schema ungültig.");
        }
    }

    public static string Text(JsonElement element)
    {
        using var stream = new MemoryStream();
        using (var writer = new Utf8JsonWriter(stream))
            Write(writer, element);
        return Encoding.UTF8.GetString(stream.ToArray());
    }

    public static string Sha256(JsonElement element) => Sha256Hex(Text(element));

    public static string Sha256Hex(string text) =>
        Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(text))).ToLowerInvariant();

    public static string Sha256Hex(ReadOnlySpan<byte> data) =>
        Convert.ToHexString(SHA256.HashData(data)).ToLowerInvariant();

    private static void Write(Utf8JsonWriter writer, JsonElement element)
    {
        switch (element.ValueKind)
        {
            case JsonValueKind.Object:
                writer.WriteStartObject();
                foreach (var property in element.EnumerateObject().OrderBy(item => item.Name, StringComparer.Ordinal))
                {
                    writer.WritePropertyName(property.Name);
                    Write(writer, property.Value);
                }
                writer.WriteEndObject();
                break;
            case JsonValueKind.Array:
                writer.WriteStartArray();
                foreach (var item in element.EnumerateArray())
                    Write(writer, item);
                writer.WriteEndArray();
                break;
            case JsonValueKind.String:
                writer.WriteStringValue(element.GetString());
                break;
            case JsonValueKind.Number:
                writer.WriteRawValue(element.GetRawText(), skipInputValidation: false);
                break;
            case JsonValueKind.True:
                writer.WriteBooleanValue(true);
                break;
            case JsonValueKind.False:
                writer.WriteBooleanValue(false);
                break;
            case JsonValueKind.Null:
                writer.WriteNullValue();
                break;
            default:
                throw new SchemaException("Schema ungültig.");
        }
    }
}
