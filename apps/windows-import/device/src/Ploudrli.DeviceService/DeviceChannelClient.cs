using System.Net;
using System.Net.Http.Headers;
using System.Net.Security;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text;
using System.Text.Json;

namespace Ploudrli.DeviceService;

public sealed class FirmwareRejectedException : Exception
{
    public FirmwareRejectedException() : base("firmware rejected") { }
}

public sealed class DeviceChannelClient : IDeviceChannel
{
    private const string Prefix = "api/clinic/v1/device-service";
    private readonly HttpClient _http;
    private readonly IDeviceLog _log;

    public DeviceChannelClient(HttpClient http, IDeviceLog log)
    {
        _http = http;
        _log = log;
    }

    public static HttpMessageHandler CreateHandler(StationCredential credential)
    {
        if (credential.ClientCertificatePfx is not { Length: > 0 })
            throw new InvalidOperationException("Ein Client-Zertifikat ist erforderlich.");
        var certificate = X509CertificateLoader.LoadPkcs12(
            credential.ClientCertificatePfx,
            credential.PfxPassword,
            X509KeyStorageFlags.EphemeralKeySet);
        var now = DateTime.UtcNow;
        if (now < certificate.NotBefore.ToUniversalTime() || now > certificate.NotAfter.ToUniversalTime())
            throw new InvalidOperationException("Das Client-Zertifikat liegt ausserhalb seiner Gültigkeit.");
        var pin = credential.PinnedServerKeySha256;
        if (pin is { Length: > 0 } && !WireRules.IsSha256(pin))
            throw new InvalidOperationException("Der Server-Pin ist ungültig.");
        var handler = new HttpClientHandler
        {
            ClientCertificateOptions = ClientCertificateOption.Manual,
            AllowAutoRedirect = false,
            UseCookies = false,
            SslProtocols = System.Security.Authentication.SslProtocols.Tls12 | System.Security.Authentication.SslProtocols.Tls13
        };
        if (pin is { Length: > 0 })
        {
            handler.ServerCertificateCustomValidationCallback = (_, serverCertificate, _, errors) =>
            {
                if (serverCertificate is null
                    || (errors & SslPolicyErrors.RemoteCertificateNameMismatch) != 0
                    || (errors & SslPolicyErrors.RemoteCertificateNotAvailable) != 0)
                    return false;
                var key = SHA256.HashData(serverCertificate.GetPublicKey());
                return string.Equals(Convert.ToHexString(key), pin, StringComparison.OrdinalIgnoreCase);
            };
        }
        handler.ClientCertificates.Add(certificate);
        return handler;
    }

    public async Task ReportStatesAsync(IReadOnlyList<StateReport> devices, CancellationToken cancellationToken)
    {
        using var stream = new MemoryStream();
        using (var writer = new Utf8JsonWriter(stream))
        {
            writer.WriteStartObject();
            writer.WritePropertyName("devices");
            writer.WriteStartArray();
            foreach (var device in devices)
                WriteState(writer, device);
            writer.WriteEndArray();
            writer.WriteEndObject();
        }
        await Send("PUT", Prefix + "/states", stream.ToArray(), null, cancellationToken);
    }

    public async Task<IReadOnlyList<JobSummary>> GetJobsAsync(CancellationToken cancellationToken)
    {
        var json = await Send("GET", Prefix + "/jobs", null, null, cancellationToken);
        return JobSummary.ParseList(json);
    }

    public async Task<ClaimedJob> ClaimAsync(string jobId, string serial, string observedStateSha256, string idempotencyKey, CancellationToken cancellationToken)
    {
        using var stream = new MemoryStream();
        using (var writer = new Utf8JsonWriter(stream))
        {
            writer.WriteStartObject();
            writer.WriteString("serial", serial);
            writer.WriteString("observed_state_sha256", observedStateSha256);
            writer.WriteEndObject();
        }
        var bytes = await SendBytes("POST", Prefix + "/jobs/" + Escape(jobId) + "/claim", stream.ToArray(), idempotencyKey, cancellationToken);
        try
        {
            return ClaimedJob.Parse(bytes);
        }
        finally
        {
            CryptographicOperations.ZeroMemory(bytes);
        }
    }

    public async Task<WritePermit> PermitWriteAsync(string jobId, string leaseId, CancellationToken cancellationToken)
    {
        if (!WireRules.IsToken(leaseId, 36))
            throw new SchemaException("Schema ungültig.");
        using var stream = new MemoryStream();
        using (var writer = new Utf8JsonWriter(stream))
        {
            writer.WriteStartObject();
            writer.WriteString("lease_id", leaseId);
            writer.WriteEndObject();
        }
        var json = await Send("POST", Prefix + "/jobs/" + Escape(jobId) + "/write-permit", stream.ToArray(), null, cancellationToken);
        return WritePermit.Parse(json);
    }

    public async Task ReportResultAsync(string jobId, JobResult result, string idempotencyKey, CancellationToken cancellationToken)
    {
        using var stream = new MemoryStream();
        using (var writer = new Utf8JsonWriter(stream))
        {
            writer.WriteStartObject();
            writer.WriteString("outcome", result.Outcome);
            writer.WritePropertyName("results");
            writer.WriteStartArray();
            foreach (var row in result.Results)
            {
                writer.WriteStartObject();
                writer.WriteString("key", row.Key);
                writer.WriteString("status", row.Status);
                writer.WriteEndObject();
            }
            writer.WriteEndArray();
            writer.WriteString("before_state_sha256", result.BeforeStateSha256);
            writer.WriteString("after_state_sha256", result.AfterStateSha256);
            writer.WritePropertyName("after_state");
            if (result.AfterState is null)
                writer.WriteNullValue();
            else
                WriteState(writer, result.AfterState);
            writer.WriteString("firmware_version_after", result.FirmwareVersionAfter);
            writer.WriteString("detail", result.Detail);
            writer.WriteString("lease_id", result.LeaseId);
            writer.WriteEndObject();
        }
        _ = await Send("POST", Prefix + "/jobs/" + Escape(jobId) + "/result", stream.ToArray(), idempotencyKey, cancellationToken);
    }

    public async Task<byte[]> DownloadFirmwareAsync(string packageId, int maxBytes, CancellationToken cancellationToken)
    {
        var path = Prefix + "/firmware/" + Escape(packageId);
        using var request = new HttpRequestMessage(HttpMethod.Get, path);
        request.Headers.Range = new RangeHeaderValue(0, null);
        using var response = await _http.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, cancellationToken);
        _log.Info("GET " + path + " " + (int)response.StatusCode);
        if (response.StatusCode is not (HttpStatusCode.OK or HttpStatusCode.PartialContent))
            throw new FirmwareRejectedException();
        byte[] bytes;
        try
        {
            bytes = await ReadLimited(response.Content, maxBytes, cancellationToken);
        }
        catch (DeviceChannelException)
        {
            throw new FirmwareRejectedException();
        }
        var advertised = response.Headers.TryGetValues("X-Content-SHA256", out var values) ? values.FirstOrDefault() : null;
        var actual = CanonicalJson.Sha256Hex(bytes);
        if (advertised is { Length: > 0 } && !string.Equals(advertised, actual, StringComparison.OrdinalIgnoreCase))
            throw new FirmwareRejectedException();
        return bytes;
    }

    private async Task<string> Send(string method, string path, byte[]? body, string? idempotencyKey, CancellationToken cancellationToken) =>
        Encoding.UTF8.GetString(await SendBytes(method, path, body, idempotencyKey, cancellationToken));

    private async Task<byte[]> SendBytes(string method, string path, byte[]? body, string? idempotencyKey, CancellationToken cancellationToken)
    {
        using var request = new HttpRequestMessage(new HttpMethod(method), path);
        if (body is not null)
        {
            request.Content = new ByteArrayContent(body);
            request.Content.Headers.ContentType = new MediaTypeHeaderValue("application/json");
        }
        if (!string.IsNullOrEmpty(idempotencyKey))
            request.Headers.TryAddWithoutValidation("Idempotency-Key", idempotencyKey);
        using var response = await _http.SendAsync(request, cancellationToken);
        _log.Info(method + " " + path + " " + (int)response.StatusCode);
        if (response.StatusCode == HttpStatusCode.TooManyRequests)
            throw new DeviceChannelBusyException(RetryAfter(response));
        var bytes = await ReadLimited(response.Content, CanonicalJson.MaxDocumentBytes, cancellationToken);
        if (!response.IsSuccessStatusCode)
            throw new DeviceChannelException("Antwort abgelehnt.");
        return bytes;
    }

    /// <summary>Retry-After in seconds, bounded to 1 s .. 1 h (M5).</summary>
    public static TimeSpan RetryAfter(HttpResponseMessage response)
    {
        var delta = response.Headers.RetryAfter?.Delta;
        var seconds = delta is { } value ? value.TotalSeconds : 60;
        return TimeSpan.FromSeconds(Math.Clamp(seconds, 1, 3600));
    }

    private static async Task<byte[]> ReadLimited(HttpContent content, int max, CancellationToken cancellationToken)
    {
        var length = content.Headers.ContentLength;
        if (length is > 0 && length > max)
            throw new DeviceChannelException("Antwort abgelehnt.");
        await using var stream = await content.ReadAsStreamAsync(cancellationToken);
        using var buffer = new MemoryStream();
        var chunk = new byte[8192];
        while (true)
        {
            var read = await stream.ReadAsync(chunk, cancellationToken);
            if (read == 0)
                break;
            if (buffer.Length + read > max)
                throw new DeviceChannelException("Antwort abgelehnt.");
            buffer.Write(chunk, 0, read);
        }
        return buffer.ToArray();
    }

    private static void WriteState(Utf8JsonWriter writer, StateReport device)
    {
        writer.WriteStartObject();
        writer.WriteString("adapter", device.Adapter);
        writer.WritePropertyName("capabilities");
        writer.WriteStartObject();
        foreach (var pair in device.Capabilities.OrderBy(item => item.Key, StringComparer.Ordinal))
        {
            if (pair.Key is not ("author_list" or "recording_encryption" or "power_saving"))
                continue;
            writer.WriteBoolean(pair.Key, pair.Value);
        }
        writer.WriteEndObject();
        writer.WriteString("device_type", device.DeviceType);
        writer.WriteString("firmware_version", device.FirmwareVersion);
        writer.WriteString("pnp_instance_id_sha256", device.PnpInstanceIdSha256);
        writer.WriteString("serial", device.Serial);
        writer.WritePropertyName("settings");
        using var settings = JsonDocument.Parse(device.SettingsJson);
        settings.RootElement.WriteTo(writer);
        writer.WriteEndObject();
    }

    private static string Escape(string value)
    {
        if (!WireRules.IsToken(value, 80))
            throw new SchemaException("Schema ungültig.");
        return Uri.EscapeDataString(value);
    }
}
