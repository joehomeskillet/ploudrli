using System.Globalization;
using System.Security.Cryptography;
using System.Text;

namespace Ploudrli.DeviceService;

public static class JobSignature
{
    public const string Label = "ploudrli-device-job-v1";

    public static string Sign(
        byte[] key,
        string jobId,
        string kind,
        string stationId,
        string deviceType,
        string serial,
        string payloadSha256,
        string expiresAt)
    {
        var text = Canonical(jobId, kind, stationId, deviceType, serial, payloadSha256, expiresAt);
        return Convert.ToHexString(HMACSHA256.HashData(key, Encoding.UTF8.GetBytes(text))).ToLowerInvariant();
    }

    public static string Canonical(
        string jobId,
        string kind,
        string stationId,
        string deviceType,
        string serial,
        string payloadSha256,
        string expiresAt)
    {
        return string.Join(
            '\n',
            Label,
            jobId,
            kind,
            stationId,
            deviceType,
            serial,
            payloadSha256,
            expiresAt);
    }

    public static bool Verify(byte[] key, JobHead job, string ownStationId, DateTimeOffset now)
    {
        if (key.Length != 32)
            return false;
        if (!string.Equals(job.StationId, ownStationId, StringComparison.Ordinal))
            return false;
        if (!WireRules.IsExpiry(job.ExpiresAt) || !ExpiresInFuture(job.ExpiresAt, now))
            return false;
        if (!WireRules.IsSha256(job.PayloadSha256) || !WireRules.IsSha256(job.Signature))
            return false;
        byte[] actual;
        try
        {
            actual = Convert.FromHexString(job.Signature);
        }
        catch (FormatException)
        {
            return false;
        }
        var expected = HMACSHA256.HashData(key, Encoding.UTF8.GetBytes(Canonical(
            job.JobId, job.Kind, job.StationId, job.DeviceType, job.Serial, job.PayloadSha256, job.ExpiresAt)));
        return expected.Length == actual.Length && CryptographicOperations.FixedTimeEquals(expected, actual);
    }

    public static bool ExpiresInFuture(string expiresAt, DateTimeOffset now)
    {
        if (!DateTimeOffset.TryParseExact(
                expiresAt,
                "yyyy-MM-dd'T'HH:mm:ss'Z'",
                CultureInfo.InvariantCulture,
                DateTimeStyles.AssumeUniversal | DateTimeStyles.AdjustToUniversal,
                out var expires))
            return false;
        return expires > now;
    }
}

public static class WireRules
{
    public static bool IsToken(string? value, int max)
    {
        if (string.IsNullOrEmpty(value) || value.Length > max)
            return false;
        foreach (var ch in value)
        {
            if (ch is not ((>= 'A' and <= 'Z') or (>= 'a' and <= 'z') or (>= '0' and <= '9') or '-' or '_' or '.'))
                return false;
        }
        return true;
    }

    public static bool IsSha256(string? value) =>
        value is { Length: 64 } && value.All(Uri.IsHexDigit);

    public static bool IsExpiry(string? value) =>
        value is { Length: 20 } && JobSignature.ExpiresInFuture(value, DateTimeOffset.MinValue);

    public static bool IsKind(string? value) =>
        value is JobKinds.ReadState or JobKinds.ApplySettings or JobKinds.UpdateFirmware;
}

public static class JobKinds
{
    public const string ReadState = "read_state";
    public const string ApplySettings = "apply_settings";
    public const string UpdateFirmware = "update_firmware";
}

public static class JobOutcomes
{
    public const string Applied = "applied";
    public const string Unchanged = "unchanged";
    public const string PartiallyApplied = "partially_applied";
    public const string Refused = "refused";
    public const string Failed = "failed";
    public const string Unknown = "unknown";
    /// <summary>Client only, never sent: the server reports an open or unknown import; try again next cycle.</summary>
    public const string Deferred = "deferred";
}
