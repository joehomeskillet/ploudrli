using System.Runtime.Versioning;
using System.Security.AccessControl;
using System.Security.Cryptography;
using System.Security.Principal;
using System.Text;
using System.Text.Json;

namespace Ploudrli.DeviceService;

public sealed class SecretStoreException : Exception
{
    public SecretStoreException(string message) : base(message) { }

    public SecretStoreException(string message, Exception inner) : base(message, inner) { }
}

public sealed class DpapiJobKeyStore
{
    private static readonly byte[] Entropy = Encoding.UTF8.GetBytes("Ploudrli.DeviceService.job-key.v1");
    private readonly string _path;

    public DpapiJobKeyStore(string path)
    {
        if (!OperatingSystem.IsWindows())
            throw new PlatformNotSupportedException("DPAPI secret store requires Windows.");
        if (string.IsNullOrWhiteSpace(path))
            throw new InvalidOperationException("SecretFilePath is required.");
        _path = path;
    }

    public StationCredential Read()
    {
        if (!OperatingSystem.IsWindows())
            throw new PlatformNotSupportedException("DPAPI secret store requires Windows.");
        if (!File.Exists(_path))
            throw new SecretStoreException("Secret file was not found.");
        RequireRestrictedAcl(_path);
        byte[]? raw = null;
        try
        {
            try
            {
                raw = ProtectedData.Unprotect(File.ReadAllBytes(_path), Entropy, DataProtectionScope.CurrentUser);
            }
            catch (Exception ex) when (ex is CryptographicException or IOException or UnauthorizedAccessException)
            {
                throw new SecretStoreException("Secret file could not be unprotected.", ex);
            }
            try
            {
                var parsed = JsonSerializer.Deserialize<SecretFile>(raw) ?? throw new SecretStoreException("Secret file is incomplete.");
                var key = Convert.FromBase64String(parsed.JobKeyBase64);
                if (!WireRules.IsToken(parsed.StationId, 80) || key.Length != 32)
                    throw new SecretStoreException("Secret file is incomplete.");
                return new StationCredential
                {
                    StationId = parsed.StationId,
                    JobKey = key,
                    ClientCertificatePfx = string.IsNullOrEmpty(parsed.PfxBase64) ? null : Convert.FromBase64String(parsed.PfxBase64),
                    PfxPassword = parsed.PfxPassword,
                    PinnedServerKeySha256 = parsed.PinnedServerKeySha256
                };
            }
            catch (SecretStoreException)
            {
                throw;
            }
            catch (Exception ex) when (ex is JsonException or FormatException)
            {
                throw new SecretStoreException("Secret file could not be read.", ex);
            }
        }
        finally
        {
            if (raw is not null)
                CryptographicOperations.ZeroMemory(raw);
        }
    }

    [SupportedOSPlatform("windows")]
    private static void RequireRestrictedAcl(string path)
    {
        var broad = new[]
        {
            new SecurityIdentifier(WellKnownSidType.WorldSid, null),
            new SecurityIdentifier(WellKnownSidType.BuiltinUsersSid, null),
            new SecurityIdentifier(WellKnownSidType.AuthenticatedUserSid, null)
        };
        AuthorizationRuleCollection rules;
        try
        {
            rules = new FileInfo(path).GetAccessControl().GetAccessRules(true, true, typeof(SecurityIdentifier));
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or System.Security.SecurityException
            or InvalidOperationException or PlatformNotSupportedException or PrivilegeNotHeldException
            or IdentityNotMappedException)
        {
            throw new SecretStoreException("Secret file ACL could not be verified. Refusing to open it.", ex);
        }
        foreach (FileSystemAccessRule rule in rules)
        {
            if (rule.AccessControlType == AccessControlType.Allow
                && broad.Contains(rule.IdentityReference)
                && (rule.FileSystemRights & (FileSystemRights.ReadData | FileSystemRights.FullControl)) != 0)
                throw new SecretStoreException("Secret file ACL is too broad.");
        }
    }

    private sealed class SecretFile
    {
        public string StationId { get; set; } = "";
        public string JobKeyBase64 { get; set; } = "";
        public string? PfxBase64 { get; set; }
        public string? PfxPassword { get; set; }
        public string? PinnedServerKeySha256 { get; set; }
    }
}
