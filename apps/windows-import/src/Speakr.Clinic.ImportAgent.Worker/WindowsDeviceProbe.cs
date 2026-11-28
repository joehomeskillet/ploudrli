using System.Management;
using System.Runtime.InteropServices;

namespace Speakr.Clinic.ImportAgent.Worker;

internal static class WindowsDeviceProbe
{
    internal static DeviceReading? Observe(AllowedRoot root)
    {
        if (!OperatingSystem.IsWindows() || root.Device is not { } device)
            return null;

        // Escape configured instance IDs as WQL string literals.
        var id = device.PnpInstanceId.Replace(@"\", @"\\", StringComparison.Ordinal)
            .Replace("\"", "\\\"", StringComparison.Ordinal)
            .Replace("'", @"\'", StringComparison.Ordinal);
        var query = $"SELECT Present, ConfigManagerErrorCode FROM Win32_PnPEntity WHERE DeviceID = '{id}'";
        try
        {
            using var searcher = new ManagementObjectSearcher(query)
            {
                Options = new System.Management.EnumerationOptions { Timeout = TimeSpan.FromSeconds(5) }
            };
            using var results = searcher.Get();
            foreach (ManagementObject entity in results)
            {
                using var row = entity;
                if (row["Present"] is not bool present)
                    return null;
                var driver = DriverStatus(row["ConfigManagerErrorCode"] as uint?);
                return new DeviceReading(present, driver,
                    present && driver == "available" && IsApprovedVolumeMounted(root.Path, device.VolumeId));
            }
            return new DeviceReading(false, "unknown", false);
        }
        catch (Exception ex) when (ex is ManagementException or COMException or UnauthorizedAccessException or TimeoutException)
        {
            return null;
        }
    }

    internal static string DriverStatus(uint? code) => code switch
    {
        0 => "available",
        28 => "missing",
        _ => "unknown"
    };

    private static bool IsApprovedVolumeMounted(string path, Guid volumeId)
    {
        // Windows mounts the approved volume at an administrator-owned folder.
        // ResolveLinkTarget expands relative links, so a plain folder or a reused letter cannot match.
        try
        {
            var target = Directory.ResolveLinkTarget(Path.TrimEndingDirectorySeparator(path), returnFinalTarget: false);
            var volume = $"Volume{{{volumeId:D}}}";
            var name = target?.ToString().TrimEnd('\\');
            return (string.Equals(name, volume, StringComparison.OrdinalIgnoreCase)
                    || string.Equals(name, @"\\?\" + volume, StringComparison.OrdinalIgnoreCase))
                && Directory.Exists(path);
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
        {
            return false;
        }
    }
}
