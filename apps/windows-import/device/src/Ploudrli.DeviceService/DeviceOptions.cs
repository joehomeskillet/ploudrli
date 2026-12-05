namespace Ploudrli.DeviceService;

public sealed class AllowEntry
{
    public string DeviceType { get; set; } = "";
    public int VendorId { get; set; }
    public int ProductId { get; set; }
}

public sealed class DeviceOptions
{
    /// <summary>Lower bound for the polling interval; the server budget per station assumes it (M5).</summary>
    public const int MinPollIntervalSeconds = 10;

    public string StationId { get; set; } = "";
    public string ServerBaseUrl { get; set; } = "";
    public string SecretFilePath { get; set; } = "";
    public int PollIntervalSeconds { get; set; } = 15;
    public int HttpTimeoutSeconds { get; set; } = 30;
    public string Adapter { get; set; } = "simulator";
    public string SimulatorDevicesPath { get; set; } = "";
    public string PinnedServerKeySha256 { get; set; } = "";
    public List<AllowEntry> AllowList { get; set; } = [];

    public void Validate()
    {
        if (!WireRules.IsToken(StationId, 80))
            throw new InvalidOperationException("Die Station ist nicht konfiguriert.");
        _ = RequireHttpsServer();
        if (PollIntervalSeconds < MinPollIntervalSeconds || PollIntervalSeconds > 3600 || HttpTimeoutSeconds is < 1 or > 300)
            throw new InvalidOperationException("Das Abholintervall ist ungültig.");
        if (!string.Equals(Adapter, "simulator", StringComparison.Ordinal))
            throw new InvalidOperationException("Nur der Simulator ist in diesem Paket enthalten.");
        if (!string.IsNullOrEmpty(PinnedServerKeySha256) && !WireRules.IsSha256(PinnedServerKeySha256))
            throw new InvalidOperationException("Der Server-Pin ist ungültig.");
        if (string.IsNullOrWhiteSpace(SecretFilePath))
            throw new InvalidOperationException("Der Schlüsselpfad fehlt.");
        _ = DeviceAllowList.From(AllowList);
    }

    public Uri RequireHttpsServer()
    {
        var address = ServerBaseUrl.Trim();
        if (!Uri.TryCreate(address, UriKind.Absolute, out var uri) || uri.Scheme != Uri.UriSchemeHttps
            || uri.Host.Length == 0 || uri.UserInfo.Length != 0
            || address.Contains('?') || address.Contains('#') || address.Split('/')[2].Contains('@'))
            throw new InvalidOperationException("Die HTTPS-Serveradresse darf keine Zugangsdaten, Suchparameter oder Fragmentkennung enthalten.");
        return uri.AbsolutePath.EndsWith('/') ? uri : new Uri(uri.AbsoluteUri + "/");
    }
}

public sealed class StationCredential
{
    public required string StationId { get; init; }
    public required byte[] JobKey { get; init; }
    public byte[]? ClientCertificatePfx { get; init; }
    public string? PfxPassword { get; init; }
    public string? PinnedServerKeySha256 { get; init; }

    public override string ToString() => "StationCredential(" + StationId + ")";
}
