using System.Text.Json;
using Speakr.Clinic.ImportAgent.Worker;

namespace Speakr.Clinic.ImportAgent.Tests;

public class DeviceWatcherTests
{
    [Fact]
    public async Task Reconnect_reports_one_device_and_stabilizes_the_same_snapshot_again()
    {
        var parent = Temp.Dir();
        var spool = Temp.Dir();
        var root = Path.Combine(parent, "mounted");
        var offline = Path.Combine(parent, "offline");
        var now = DateTimeOffset.Parse("2026-01-02T00:00:00Z");
        try
        {
            Temp.Write(Path.Combine(root, "note.dss"), "synthetic");
            var options = DeviceOptions(root, spool);
            var server = new SimulatorImportServer();
            var ready = new DeviceReading(true, "available", true);
            var reading = ready;
            var agent = ImportOrchestrator.Create(options, server, Temp.Key(), deviceProbe: _ => reading);

            var first = Assert.Single((await Temp.Stabilize(agent, now)).Inventory);
            var initialReport = Assert.Single(server.LastInventory!.DeviceReports!);
            var initialDevice = Assert.Single(initialReport.Devices);
            Assert.Equal(new DeviceObservationWire("root-a", "PHILIPS-9600", "available"), initialDevice);
            Directory.Move(root, offline);
            reading = new DeviceReading(false, "unknown", false);
            Assert.Empty((await agent.RunOnceAsync(now.AddSeconds(6))).Inventory);
            Assert.Empty(Assert.Single(server.LastInventory!.DeviceReports!).Devices);

            Directory.Move(offline, root);
            reading = ready;
            Assert.Empty((await agent.RunOnceAsync(now.AddSeconds(8))).Inventory);
            var after = Assert.Single((await Temp.Stabilize(agent, now.AddSeconds(10))).Inventory);
            Assert.Equal(first, after);
            var payload = JsonSerializer.Serialize(server.LastInventory, ImportJson.Options);
            using var json = JsonDocument.Parse(payload);
            var report = Assert.Single(json.RootElement.GetProperty("device_reports").EnumerateArray());
            Assert.Equal("root-a", report.GetProperty("root_id").GetString());
            var device = Assert.Single(report.GetProperty("devices").EnumerateArray());
            Assert.Equal("root-a", device.GetProperty("device_id").GetString());
            Assert.Equal("PHILIPS-9600", device.GetProperty("device_type").GetString());
            Assert.Equal("available", device.GetProperty("driver_status").GetString());
            Assert.Single(json.RootElement.GetProperty("items").EnumerateArray());
            Assert.DoesNotContain("LOCAL-SERIAL", payload, StringComparison.Ordinal);
            Assert.DoesNotContain(options.AllowedRoots[0].Device!.VolumeId.ToString("D"), payload);
            Assert.DoesNotContain(JsonSerializer.Serialize(root).Trim('"'), payload);
            Assert.Equal(0, server.IngestCount);
        }
        finally
        {
            Temp.Delete(parent, spool);
        }
    }

    [Fact]
    public async Task Disabled_types_never_probe_and_nonready_devices_never_emit_files()
    {
        var root = Temp.Dir();
        var spool = Temp.Dir();
        try
        {
            Temp.Write(Path.Combine(root, "unapproved-mount.dss"), "synthetic");
            var options = DeviceOptions(root, spool);
            options.StabilitySamples = 1;
            options.DisabledDeviceTypes.Add("PHILIPS-9600");
            var server = new SimulatorImportServer();
            var probes = 0;
            DeviceReading? reading = new(true, "missing", false);
            var agent = ImportOrchestrator.Create(options, server, Temp.Key(), deviceProbe: _ =>
            {
                probes++;
                return reading;
            });
            var now = DateTimeOffset.Parse("2026-01-02T00:00:00Z");

            Assert.Empty((await agent.RunOnceAsync(now)).Inventory);
            Assert.Empty(Assert.Single(server.LastInventory!.DeviceReports!).Devices);
            Assert.Equal(0, probes);

            options.DisabledDeviceTypes.Clear();
            Assert.Empty((await agent.RunOnceAsync(now.AddSeconds(2))).Inventory);
            Assert.Equal("missing", Assert.Single(Assert.Single(server.LastInventory!.DeviceReports!).Devices).DriverStatus);
            reading = null;
            Assert.Empty((await agent.RunOnceAsync(now.AddSeconds(4))).Inventory);
            Assert.Null(server.LastInventory!.DeviceReports);
            reading = new DeviceReading(true, "available", false);
            Assert.Empty((await agent.RunOnceAsync(now.AddSeconds(6))).Inventory);
            Assert.Equal("available", Assert.Single(Assert.Single(server.LastInventory!.DeviceReports!).Devices).DriverStatus);
            Assert.Equal(3, probes);
        }
        finally
        {
            Temp.Delete(root, spool);
        }
    }

    [Fact]
    public void Pnp_status_distinguishes_working_missing_and_unclassified_drivers()
    {
        Assert.Equal("available", WindowsDeviceProbe.DriverStatus(0));
        Assert.Equal("missing", WindowsDeviceProbe.DriverStatus(28));
        Assert.Equal("unknown", WindowsDeviceProbe.DriverStatus(31));
        Assert.Equal("unknown", WindowsDeviceProbe.DriverStatus(null));
    }

    private static AgentOptions DeviceOptions(string root, string spool)
    {
        var options = Temp.Options(root, spool);
        options.AllowedRoots[0].Device = new RemovableDevice
        {
            Type = "Philips-9600",
            PnpInstanceId = @"USB\VID_0000&PID_0000\LOCAL-SERIAL",
            VolumeId = Guid.NewGuid()
        };
        return options;
    }
}
