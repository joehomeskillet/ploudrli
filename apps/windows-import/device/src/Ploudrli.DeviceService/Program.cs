using System.Text.Json;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Options;

namespace Ploudrli.DeviceService;

public static class Program
{
    public static int Main(string[] args)
    {
        try
        {
            using var host = BuildHost(args);
            _ = host.Services.GetRequiredService<StationCredential>();
            _ = host.Services.GetRequiredService<DeviceAllowList>();
            host.Run();
            return 0;
        }
        catch (Exception ex) when (ex is InvalidOperationException or PlatformNotSupportedException or IOException
            or JsonException or SecretStoreException)
        {
            Console.Error.WriteLine("Der Gerätedienst konnte nicht starten. Prüfen Sie die Konfiguration dieser Station.");
            return 1;
        }
    }

    private static IHost BuildHost(string[] args)
    {
        var builder = Host.CreateApplicationBuilder(args);
        builder.Services.AddWindowsService(options => options.ServiceName = "PloudrliDeviceService");
        builder.Services.Configure<DeviceOptions>(builder.Configuration.GetSection("DeviceService"));
        builder.Services.AddSingleton<RedactingLog>();
        builder.Services.AddSingleton<IDeviceLog>(services => services.GetRequiredService<RedactingLog>());
        builder.Services.AddSingleton(services =>
        {
            var options = services.GetRequiredService<IOptions<DeviceOptions>>().Value;
            options.Validate();
            if (!OperatingSystem.IsWindows())
                throw new PlatformNotSupportedException("Der Gerätedienst speichert den Schlüssel mit DPAPI und braucht Windows.");
            var stored = new DpapiJobKeyStore(options.SecretFilePath).Read();
            if (!string.Equals(stored.StationId, options.StationId, StringComparison.Ordinal))
                throw new InvalidOperationException("Der Schlüssel gehört zu einer anderen Station.");
            return new StationCredential
            {
                StationId = stored.StationId,
                JobKey = stored.JobKey,
                ClientCertificatePfx = stored.ClientCertificatePfx,
                PfxPassword = stored.PfxPassword,
                PinnedServerKeySha256 = string.IsNullOrEmpty(options.PinnedServerKeySha256)
                    ? stored.PinnedServerKeySha256
                    : options.PinnedServerKeySha256
            };
        });
        builder.Services.AddSingleton(services => DeviceAllowList.From(services.GetRequiredService<IOptions<DeviceOptions>>().Value.AllowList));
        builder.Services.AddSingleton(services => new SimulatorDeviceAdapter(services.GetRequiredService<DeviceAllowList>()));
        builder.Services.AddSingleton<IDeviceAdapter>(services => services.GetRequiredService<SimulatorDeviceAdapter>());
        builder.Services.AddSingleton<IImportTransferLock, ClosedImportLock>();
        builder.Services.AddSingleton(services =>
        {
            var options = services.GetRequiredService<IOptions<DeviceOptions>>().Value;
            var credential = services.GetRequiredService<StationCredential>();
            var handler = DeviceChannelClient.CreateHandler(credential);
            return new HttpClient(handler, disposeHandler: true)
            {
                BaseAddress = options.RequireHttpsServer(),
                Timeout = TimeSpan.FromSeconds(options.HttpTimeoutSeconds)
            };
        });
        builder.Services.AddSingleton<IDeviceChannel>(services =>
            new DeviceChannelClient(services.GetRequiredService<HttpClient>(), services.GetRequiredService<IDeviceLog>()));
        builder.Services.AddSingleton(services => new DeviceSession(
            services.GetRequiredService<IDeviceChannel>(),
            services.GetRequiredService<IDeviceAdapter>(),
            services.GetRequiredService<IImportTransferLock>(),
            services.GetRequiredService<IDeviceLog>(),
            services.GetRequiredService<StationCredential>()));
        builder.Services.AddHostedService<DeviceWorker>();
        return builder.Build();
    }
}
