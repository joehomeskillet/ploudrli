namespace Ploudrli.DeviceService;

public static class VolumeGuard
{
    public static bool TryAdmit(string rootPath, string candidatePath, out string fullPath)
    {
        fullPath = "";
        if (string.IsNullOrWhiteSpace(rootPath) || string.IsNullOrWhiteSpace(candidatePath))
            return false;
        string root;
        string full;
        try
        {
            root = Path.GetFullPath(rootPath);
            full = Path.GetFullPath(candidatePath);
        }
        catch (Exception ex) when (ex is ArgumentException or NotSupportedException or PathTooLongException)
        {
            return false;
        }
        var prefix = root.TrimEnd(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar) + Path.DirectorySeparatorChar;
        if (!full.StartsWith(prefix, OperatingSystem.IsWindows() ? StringComparison.OrdinalIgnoreCase : StringComparison.Ordinal))
            return false;
        var relative = full[prefix.Length..];
        if (relative.Length == 0 || relative.Contains(Path.DirectorySeparatorChar) || relative.Contains(Path.AltDirectorySeparatorChar))
            return false;
        if (File.Exists(full))
        {
            if ((File.GetAttributes(full) & FileAttributes.ReparsePoint) != 0)
                return false;
            if (new FileInfo(full).LinkTarget is not null)
                return false;
        }
        fullPath = full;
        return true;
    }
}

public static class DeviceVolume
{
    public static void WriteOnly(string root, string fileName, ReadOnlySpan<byte> bytes)
    {
        if (fileName.Length == 0 || fileName.IndexOfAny(['/', '\\', ':']) >= 0 || fileName is "." or "..")
            throw new InvalidOperationException("Dateiname abgelehnt.");
        if (!VolumeGuard.TryAdmit(root, Path.Combine(root, fileName), out var full))
            throw new InvalidOperationException("Pfad abgelehnt.");
        File.WriteAllBytes(full, bytes.ToArray());
    }
}
