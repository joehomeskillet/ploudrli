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

public interface IDeviceLog
{
    void Info(string message);
    void Error(string message);
    void Note(string? secret);
}

public sealed class RedactingLog : IDeviceLog
{
    private readonly ILogger? _logger;
    private readonly List<string>? _capture;
    private readonly List<string> _secrets = [];
    private readonly object _gate = new();

    public RedactingLog(ILogger<RedactingLog> logger) => _logger = logger;

    public static RedactingLog Capture(List<string> lines) => new(lines);

    private RedactingLog(List<string> capture) => _capture = capture;

    public void Note(string? secret)
    {
        if (string.IsNullOrEmpty(secret) || secret.Length < 4)
            return;
        lock (_gate)
            _secrets.Add(secret);
    }

    public void Info(string message) => Write(message, static (logger, text) => logger.LogInformation("{Message}", text));

    public void Error(string message) => Write(message, static (logger, text) => logger.LogError("{Message}", text));

    private void Write(string message, Action<ILogger, string> sink)
    {
        var clean = Scrub(message);
        _capture?.Add(clean);
        if (_logger is not null)
            sink(_logger, clean);
    }

    public string Scrub(string message)
    {
        string[] secrets;
        lock (_gate)
            secrets = _secrets.ToArray();
        foreach (var secret in secrets)
            message = message.Replace(secret, "***", StringComparison.Ordinal);
        return LogText.Clean(message, 240);
    }
}
