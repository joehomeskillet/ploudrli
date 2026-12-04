using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Options;

namespace Ploudrli.DeviceService;

public sealed class DeviceWorker(
    SimulatorDeviceAdapter simulator,
    DeviceSession session,
    IOptions<DeviceOptions> options,
    IDeviceLog log) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        var poll = TimeSpan.FromSeconds(Math.Max(1, options.Value.PollIntervalSeconds));
        while (!stoppingToken.IsCancellationRequested)
        {
            try
            {
                var ignored = simulator.Reload(options.Value.SimulatorDevicesPath);
                if (ignored > 0)
                    log.Info("ignored " + ignored);
                foreach (var device in simulator.Connected)
                    await session.HandleAsync(device.Serial, DateTimeOffset.UtcNow, stoppingToken);
            }
            catch (OperationCanceledException) when (stoppingToken.IsCancellationRequested)
            {
                break;
            }
            catch (Exception ex) when (ex is DeviceChannelException or SchemaException or DeviceLostException
                or IOException or HttpRequestException or InvalidOperationException)
            {
                log.Error("cycle failed " + ex.GetType().Name);
            }

            try
            {
                await Task.Delay(poll, stoppingToken);
            }
            catch (OperationCanceledException)
            {
                break;
            }
        }
    }
}
