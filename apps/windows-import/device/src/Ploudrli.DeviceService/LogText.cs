using Microsoft.Extensions.Logging;

namespace Ploudrli.DeviceService;

public sealed class SchemaException : Exception
{
    public SchemaException(string message) : base(message) { }
}

public sealed class DeviceChannelException : Exception
{
    public DeviceChannelException(string message) : base(message) { }
}

/// <summary>The server asked the station to slow down (HTTP 429, M5).</summary>
public sealed class DeviceChannelBusyException : Exception
{
    public DeviceChannelBusyException(TimeSpan retryAfter) : base("busy") => RetryAfter = retryAfter;

    public TimeSpan RetryAfter { get; }
}

public sealed class DeviceLostException : Exception
{
    public DeviceLostException() : base("device lost") { }
}

public sealed class ApplyFailedException : Exception
{
    public ApplyFailedException() : base("write failed") { }
}

public static class LogText
{
    public static string Clean(string? value, int max = 240)
    {
        if (string.IsNullOrEmpty(value))
            return "";
        var chars = value.Select(c => char.IsControl(c) ? '?' : c).ToArray();
        var text = new string(chars);
        return text.Length > max ? text[..max] : text;
    }
}

/// <summary>
/// Secret-free log lines only (M2): callers pass fixed texts, job ids, outcomes and HTTP status codes,
/// never a payload, a password or an exception message. The log keeps no copy of any secret.
/// </summary>
public interface IDeviceLog
{
    void Info(string message);
    void Error(string message);
}

public sealed class RedactingLog : IDeviceLog
{
    private readonly ILogger? _logger;
    private readonly List<string>? _capture;

    public RedactingLog(ILogger<RedactingLog> logger) => _logger = logger;

    public static RedactingLog Capture(List<string> lines) => new(lines);

    private RedactingLog(List<string> capture) => _capture = capture;

    public void Info(string message) => Write(message, static (logger, text) => logger.LogInformation("{Message}", text));

    public void Error(string message) => Write(message, static (logger, text) => logger.LogError("{Message}", text));

    private void Write(string message, Action<ILogger, string> sink)
    {
        var clean = Scrub(message);
        _capture?.Add(clean);
        if (_logger is not null)
            sink(_logger, clean);
    }

    public string Scrub(string message) => LogText.Clean(message, 240);
}
