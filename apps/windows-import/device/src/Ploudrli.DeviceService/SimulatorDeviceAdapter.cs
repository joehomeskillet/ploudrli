using System.Text.Json;

namespace Ploudrli.DeviceService;

public sealed class SimulatorDevice
{
    public required int VendorId { get; init; }
    public required int ProductId { get; init; }
    public required string DeviceType { get; init; }
    public required string Serial { get; init; }
    public string FirmwareVersion { get; set; } = "1.0.0";
    public DeviceSettings Settings { get; set; } = new();
    public Dictionary<string, bool> Capabilities { get; } = new(StringComparer.Ordinal)
    {
        ["author_list"] = true,
        ["recording_encryption"] = true,
        ["power_saving"] = true
    };
    public List<DeviceRecording> Recordings { get; } = [];
    public string? VolumeRoot { get; set; }
    public bool FailNextWrite { get; set; }
    public bool LoseDuringWrite { get; set; }
    public bool SawEncryptionPassword { get; private set; }
    public int ApplyCalls { get; private set; }
    public int FirmwareCalls { get; private set; }

    internal void AcceptPassword(ReadOnlyMemory<char> encryptionPassword)
    {
        if (encryptionPassword.Length > 0)
            SawEncryptionPassword = true;
    }

    internal void CountApply() => ApplyCalls++;

    internal void CountFirmware() => FirmwareCalls++;
}

public sealed class SimulatorDeviceAdapter : IDeviceAdapter
{
    private readonly DeviceAllowList _allowList;
    private readonly Dictionary<string, SimulatorDevice> _devices = new(StringComparer.Ordinal);
    private readonly HashSet<string> _lost = new(StringComparer.Ordinal);

    public SimulatorDeviceAdapter(DeviceAllowList allowList) => _allowList = allowList;

    public IReadOnlyCollection<string> Capabilities { get; } = ["author_list", "recording_encryption", "power_saving"];

    public IReadOnlyList<SimulatorDevice> Connected => _devices.Values.ToArray();

    public bool Connect(SimulatorDevice device)
    {
        if (!_allowList.Allows(device.VendorId, device.ProductId, device.DeviceType))
            return false;
        if (!WireRules.IsToken(device.Serial, 64) || !WireRules.IsToken(device.DeviceType, 32))
            return false;
        _lost.Remove(device.Serial);
        _devices[device.Serial] = device;
        return true;
    }

    public void Disconnect(string serial)
    {
        _devices.Remove(serial);
        _lost.Add(serial);
    }

    public int Reload(string? path)
    {
        if (string.IsNullOrWhiteSpace(path))
            return 0;
        var json = File.ReadAllText(path);
        using var document = CanonicalJson.ParseStrict(json);
        if (document.RootElement.ValueKind != JsonValueKind.Array)
            throw new SchemaException("Schema ungültig.");
        var ignored = 0;
        var next = new Dictionary<string, SimulatorDevice>(StringComparer.Ordinal);
        foreach (var item in document.RootElement.EnumerateArray())
        {
            var device = ReadDevice(item);
            if (device is null || !_allowList.Allows(device.VendorId, device.ProductId, device.DeviceType))
            {
                ignored++;
                continue;
            }
            next[device.Serial] = device;
        }
        _devices.Clear();
        foreach (var pair in next)
        {
            _lost.Remove(pair.Key);
            _devices[pair.Key] = pair.Value;
        }
        return ignored;
    }

    public Task<DeviceSnapshot> ReadStateAsync(string serial, CancellationToken cancellationToken)
    {
        cancellationToken.ThrowIfCancellationRequested();
        if (_lost.Contains(serial) || !_devices.TryGetValue(serial, out var device))
            throw new DeviceLostException();
        return Task.FromResult(Snapshot(device));
    }

    public Task ApplySettingsAsync(string serial, DeviceSettings changes, ReadOnlyMemory<char> encryptionPassword, CancellationToken cancellationToken)
    {
        cancellationToken.ThrowIfCancellationRequested();
        var device = Require(serial);
        device.CountApply();
        if (device.LoseDuringWrite)
        {
            _lost.Add(serial);
            _devices.Remove(serial);
            throw new DeviceLostException();
        }
        if (device.FailNextWrite)
        {
            device.FailNextWrite = false;
            throw new ApplyFailedException();
        }
        if (changes.EncryptionEnabled == true && encryptionPassword.Length == 0)
            throw new ApplyFailedException();
        device.AcceptPassword(encryptionPassword);
        device.Settings = Merge(device.Settings, changes);
        return Task.CompletedTask;
    }

    public Task ApplyFirmwareAsync(string serial, string version, ReadOnlyMemory<byte> package, CancellationToken cancellationToken)
    {
        cancellationToken.ThrowIfCancellationRequested();
        var device = Require(serial);
        device.CountFirmware();
        if (device.LoseDuringWrite)
        {
            _lost.Add(serial);
            _devices.Remove(serial);
            throw new DeviceLostException();
        }
        if (device.FailNextWrite)
        {
            device.FailNextWrite = false;
            throw new ApplyFailedException();
        }
        if (!string.IsNullOrEmpty(device.VolumeRoot))
            DeviceVolume.WriteOnly(device.VolumeRoot, "firmware.bin", package.Span);
        device.FirmwareVersion = version;
        return Task.CompletedTask;
    }

    private SimulatorDevice Require(string serial)
    {
        if (_lost.Contains(serial) || !_devices.TryGetValue(serial, out var device))
            throw new DeviceLostException();
        return device;
    }

    private static DeviceSnapshot Snapshot(SimulatorDevice device) => new()
    {
        DeviceType = device.DeviceType,
        Serial = device.Serial,
        FirmwareVersion = device.FirmwareVersion,
        Adapter = "simulator",
        PnpInstanceIdSha256 = CanonicalJson.Sha256Hex($"SIM/{device.VendorId}/{device.ProductId}/{device.Serial}"),
        Capabilities = new Dictionary<string, bool>(device.Capabilities, StringComparer.Ordinal),
        Settings = device.Settings,
        Recordings = device.Recordings.ToArray()
    };

    private static DeviceSettings Merge(DeviceSettings current, DeviceSettings changes) => new()
    {
        Authors = changes.Authors ?? current.Authors,
        DefaultAuthor = changes.DefaultAuthor ?? current.DefaultAuthor,
        EncryptionEnabled = changes.EncryptionEnabled ?? current.EncryptionEnabled,
        StandbyAfterMinutes = changes.StandbyAfterMinutes ?? current.StandbyAfterMinutes
    };

    private static SimulatorDevice? ReadDevice(JsonElement item)
    {
        if (item.ValueKind != JsonValueKind.Object)
            return null;
        int? vendor = null, product = null;
        string? type = null, serial = null, firmware = "1.0.0";
        var settings = new DeviceSettings();
        foreach (var property in item.EnumerateObject())
        {
            switch (property.Name)
            {
                case "vendor_id":
                    if (!property.Value.TryGetInt32(out var vendorId))
                        return null;
                    vendor = vendorId;
                    break;
                case "product_id":
                    if (!property.Value.TryGetInt32(out var productId))
                        return null;
                    product = productId;
                    break;
                case "device_type":
                    type = property.Value.GetString();
                    break;
                case "serial":
                    serial = property.Value.GetString();
                    break;
                case "firmware_version":
                    firmware = property.Value.GetString();
                    break;
                case "settings":
                    settings = DeviceSettings.Parse(property.Value);
                    break;
                default:
                    return null;
            }
        }
        if (vendor is null || product is null || !WireRules.IsToken(type, 32) || !WireRules.IsToken(serial, 64)
            || !WireRules.IsToken(firmware, 32))
            return null;
        return new SimulatorDevice
        {
            VendorId = vendor.Value,
            ProductId = product.Value,
            DeviceType = type!,
            Serial = serial!,
            FirmwareVersion = firmware!,
            Settings = settings
        };
    }
}
