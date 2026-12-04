namespace Ploudrli.DeviceService;

public sealed class DeviceAllowList
{
    private readonly Dictionary<(int Vendor, int Product), string> _entries;

    private DeviceAllowList(Dictionary<(int Vendor, int Product), string> entries) => _entries = entries;

    public static DeviceAllowList From(IEnumerable<AllowEntry> entries)
    {
        var map = new Dictionary<(int, int), string>();
        foreach (var entry in entries)
        {
            if (!WireRules.IsToken(entry.DeviceType, 32) || entry.VendorId is < 0 or > 65535 || entry.ProductId is < 0 or > 65535)
                throw new InvalidOperationException("Die Freigabeliste enthält einen ungültigen Eintrag.");
            if (!map.TryAdd((entry.VendorId, entry.ProductId), entry.DeviceType))
                throw new InvalidOperationException("Die Freigabeliste nennt eine Kennung doppelt.");
        }
        return new DeviceAllowList(map);
    }

    public bool Allows(int vendorId, int productId, string deviceType) =>
        _entries.TryGetValue((vendorId, productId), out var listed)
        && string.Equals(listed, deviceType, StringComparison.Ordinal);
}
