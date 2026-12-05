using System.Globalization;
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

    /// <summary>
    /// The shared canonical form (M7), byte for byte equal to Python
    /// <c>json.dumps(sort_keys=True, separators=(",", ":"), ensure_ascii=False)</c>: keys sorted by code point,
    /// no whitespace, only the escapes JSON requires (lowercase hex), all other characters as raw UTF-8.
    /// Numbers are integers. Vectors: contracts/device-canonical-vectors.json.
    /// </summary>
    public static string Text(JsonElement element)
    {
        var builder = new StringBuilder();
        Write(builder, element);
        return builder.ToString();
    }

    public static string Sha256(JsonElement element) => Sha256Hex(Text(element));

    public static string Sha256Hex(string text) =>
        Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(text))).ToLowerInvariant();

    public static string Sha256Hex(ReadOnlySpan<byte> data) =>
        Convert.ToHexString(SHA256.HashData(data)).ToLowerInvariant();

    /// <summary>Canonical text of a JSON document written by any writer.</summary>
    public static string Canonicalize(ReadOnlySpan<byte> utf8)
    {
        using var document = JsonDocument.Parse(utf8.ToArray());
        return Text(document.RootElement);
    }

    private static void Write(StringBuilder builder, JsonElement element)
    {
        switch (element.ValueKind)
        {
            case JsonValueKind.Object:
                builder.Append('{');
                var first = true;
                foreach (var property in element.EnumerateObject().OrderBy(item => item.Name, CodePointOrder.Instance))
                {
                    if (!first)
                        builder.Append(',');
                    first = false;
                    Quote(builder, property.Name);
                    builder.Append(':');
                    Write(builder, property.Value);
                }
                builder.Append('}');
                break;
            case JsonValueKind.Array:
                builder.Append('[');
                var firstItem = true;
                foreach (var item in element.EnumerateArray())
                {
                    if (!firstItem)
                        builder.Append(',');
                    firstItem = false;
                    Write(builder, item);
                }
                builder.Append(']');
                break;
            case JsonValueKind.String:
                Quote(builder, element.GetString() ?? "");
                break;
            case JsonValueKind.Number:
                if (!element.TryGetInt64(out var number))
                    throw new SchemaException("Schema ungültig.");
                builder.Append(number.ToString(CultureInfo.InvariantCulture));
                break;
            case JsonValueKind.True:
                builder.Append("true");
                break;
            case JsonValueKind.False:
                builder.Append("false");
                break;
            case JsonValueKind.Null:
                builder.Append("null");
                break;
            default:
                throw new SchemaException("Schema ungültig.");
        }
    }

    private static void Quote(StringBuilder builder, string text)
    {
        builder.Append('"');
        foreach (var ch in text)
        {
            switch (ch)
            {
                case '"': builder.Append("\\\""); break;
                case '\\': builder.Append("\\\\"); break;
                case '\b': builder.Append("\\b"); break;
                case '\f': builder.Append("\\f"); break;
                case '\n': builder.Append("\\n"); break;
                case '\r': builder.Append("\\r"); break;
                case '\t': builder.Append("\\t"); break;
                default:
                    if (ch < ' ')
                        builder.Append("\\u").Append(((int)ch).ToString("x4", CultureInfo.InvariantCulture));
                    else
                        builder.Append(ch);
                    break;
            }
        }
        builder.Append('"');
    }

    /// <summary>Code point order (Python sorts keys that way); UTF-8 byte order is code point order.</summary>
    private sealed class CodePointOrder : IComparer<string>
    {
        public static readonly CodePointOrder Instance = new();

        public int Compare(string? x, string? y) =>
            Encoding.UTF8.GetBytes(x ?? "").AsSpan().SequenceCompareTo(Encoding.UTF8.GetBytes(y ?? ""));
    }
}
