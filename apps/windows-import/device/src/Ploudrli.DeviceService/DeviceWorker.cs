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
        var poll = TimeSpan.FromSeconds(Math.Max(DeviceOptions.MinPollIntervalSeconds, options.Value.PollIntervalSeconds));
        while (!stoppingToken.IsCancellationRequested)
        {
            var wait = poll;
            try
            {
                var ignored = simulator.Reload(options.Value.SimulatorDevicesPath);
                if (ignored > 0)
                    log.Info("ignored " + ignored);
                // One state report and one job list per cycle for all connected devices (M5).
                var serials = simulator.Connected.Select(device => device.Serial).ToArray();
                if (serials.Length > 0)
                    await session.HandleCycleAsync(serials, DateTimeOffset.UtcNow, stoppingToken);
            }
            catch (OperationCanceledException) when (stoppingToken.IsCancellationRequested)
            {
                break;
            }
            catch (DeviceChannelBusyException busy)
            {
                log.Info("server busy");
                wait = busy.RetryAfter > poll ? busy.RetryAfter : poll;
            }
            catch (Exception ex) when (ex is DeviceChannelException or SchemaException or DeviceLostException
                or IOException or HttpRequestException or InvalidOperationException)
            {
                log.Error("cycle failed " + ex.GetType().Name);
            }

            try
            {
                await Task.Delay(wait, stoppingToken);
            }
            catch (OperationCanceledException)
            {
                break;
            }
        }
    }
}
