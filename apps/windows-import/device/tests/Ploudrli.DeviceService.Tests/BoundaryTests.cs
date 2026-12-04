using System.Net;
using System.Net.Http.Headers;
using System.Text;
using Ploudrli.DeviceService;

namespace Ploudrli.DeviceService.Tests;

public class BoundaryTests
{
    private static readonly string[] Forbidden =
    [
        "HttpListener", "Kestrel", "WebSocket", "Clipboard", "ProcessStartInfo", "Process.Start",
        "DllImport", "LibraryImport", "Registry", "waveIn", "HidD_", "SendInput", "UseShellExecute",
        "HidSharp", "SpeechSynthesizer"
    ];

    [Fact]
    public void Service_source_has_no_listener_shell_or_handset_sdk()
    {
        var root = SolutionRoot();
        var src = Path.Combine(root, "src");
        foreach (var file in Directory.EnumerateFiles(src, "*.cs", SearchOption.AllDirectories))
        {
            var text = File.ReadAllText(file);
            foreach (var token in Forbidden)
                Assert.DoesNotContain(token, text, StringComparison.Ordinal);
        }
        var allowedFile = new HashSet<string>(StringComparer.Ordinal)
        {
            "DpapiJobKeyStore.cs",
            "VolumeGuard.cs",
            "SimulatorDeviceAdapter.cs"
        };
        foreach (var file in Directory.EnumerateFiles(src, "*.cs", SearchOption.AllDirectories))
        {
            if (!allowedFile.Contains(Path.GetFileName(file)))
                Assert.DoesNotContain("File.", File.ReadAllText(file), StringComparison.Ordinal);
        }
        var project = File.ReadAllText(Directory.EnumerateFiles(src, "*.csproj", SearchOption.AllDirectories).Single());
        Assert.DoesNotContain("Speakr.Clinic.ImportAgent", project, StringComparison.Ordinal);
        Assert.DoesNotContain("HidSharp", project, StringComparison.Ordinal);
    }

    [Fact]
    public void Allow_list_ignores_unknown_devices_and_volume_writes_stay_on_the_root()
    {
        var adapter = new SimulatorDeviceAdapter(Support.Allow());
        Assert.False(adapter.Connect(new SimulatorDevice
        {
            VendorId = 0x0911,
            ProductId = 1,
            DeviceType = "DPM8000",
            Serial = "SYNTH-07"
        }));
        Assert.Empty(adapter.Connected);

        var root = Directory.CreateTempSubdirectory("device-volume-");
        var outside = Directory.CreateTempSubdirectory("device-outside-");
        try
        {
            Assert.False(VolumeGuard.TryAdmit(root.FullName, Path.Combine(outside.FullName, "evil.bin"), out _));
            Assert.Throws<InvalidOperationException>(() => DeviceVolume.WriteOnly(root.FullName, "../evil.bin", [1]));
            DeviceVolume.WriteOnly(root.FullName, "firmware.bin", [1, 2, 3]);
            Assert.Equal(new byte[] { 1, 2, 3 }, File.ReadAllBytes(Path.Combine(root.FullName, "firmware.bin")));
            Assert.False(File.Exists(Path.Combine(outside.FullName, "evil.bin")));
        }
        finally
        {
            root.Delete(true);
            outside.Delete(true);
        }
    }

    [Fact]
    public void Dpapi_store_refuses_this_host_and_http_server_addresses_are_rejected()
    {
        Assert.Throws<PlatformNotSupportedException>(() => new DpapiJobKeyStore("/tmp/ploudrli-device-secret"));
        var options = new DeviceOptions
        {
            StationId = "station-1",
            ServerBaseUrl = "http://clinic.example",
            SecretFilePath = "secret.bin",
            Adapter = "simulator"
        };
        Assert.Throws<InvalidOperationException>(() => options.Validate());
        Assert.Equal("StationCredential(station-1)", Support.Credential().ToString());
    }

    [Fact]
    public async Task Channel_log_keeps_status_and_omits_the_body()
    {
        var lines = new List<string>();
        var body = "{\"serial\":\"SYNTH-07\",\"observed_state_sha256\":\"" + new string('a', 64) + "\"}";
        var handler = new RecordingHandler(_ => new HttpResponseMessage(HttpStatusCode.OK)
        {
            Content = new StringContent("{\"jobs\":[]}", Encoding.UTF8, "application/json")
        });
        using var http = new HttpClient(handler) { BaseAddress = new Uri("https://clinic.example/") };
        var channel = new DeviceChannelClient(http, RedactingLog.Capture(lines));
        await channel.GetJobsAsync(CancellationToken.None);
        using var request = new HttpRequestMessage(HttpMethod.Post, "api/clinic/v1/device-service/jobs/job-1/claim");
        request.Headers.TryAddWithoutValidation("Idempotency-Key", "00000000-0000-0000-0000-000000000001");
        request.Content = new StringContent(body, Encoding.UTF8, "application/json");
        handler.Next = captured =>
        {
            Assert.Equal("00000000-0000-0000-0000-000000000001", captured.Headers.GetValues("Idempotency-Key").Single());
            Assert.Contains("observed_state_sha256", captured.Body, StringComparison.Ordinal);
            return new HttpResponseMessage(HttpStatusCode.OK)
            {
                Content = new StringContent("{\"jobs\":[]}", Encoding.UTF8, "application/json")
            };
        };
        await http.SendAsync(request);

        var claimHandler = new RecordingHandler(captured =>
        {
            Assert.Equal("00000000-0000-0000-0000-000000000009", captured.Headers.GetValues("Idempotency-Key").Single());
            Assert.Contains(new string('b', 64), captured.Body, StringComparison.Ordinal);
            return new HttpResponseMessage(HttpStatusCode.OK)
            {
                Content = new StringContent("{}", Encoding.UTF8, "application/json")
            };
        });
        using var claimHttp = new HttpClient(claimHandler) { BaseAddress = new Uri("https://clinic.example/") };
        var claimLines = new List<string>();
        var claimChannel = new DeviceChannelClient(claimHttp, RedactingLog.Capture(claimLines));
        await Assert.ThrowsAsync<SchemaException>(() => claimChannel.ClaimAsync(
            "job-1", "SYNTH-07", new string('b', 64), "00000000-0000-0000-0000-000000000009", CancellationToken.None));
        Assert.DoesNotContain(new string('b', 64), string.Join('\n', claimLines), StringComparison.Ordinal);
        Assert.Contains("POST api/clinic/v1/device-service/jobs/job-1/claim 200", claimLines);
        Assert.Contains("GET api/clinic/v1/device-service/jobs 200", lines);
        Assert.DoesNotContain("power_saving", string.Join('\n', lines), StringComparison.Ordinal);
    }

    [Fact]
    public void Empty_client_certificate_is_refused()
    {
        var credential = new StationCredential { StationId = "station-1", JobKey = Support.Key, ClientCertificatePfx = [] };
        Assert.Throws<InvalidOperationException>(() => DeviceChannelClient.CreateHandler(credential));
    }

    private static string SolutionRoot()
    {
        var dir = new DirectoryInfo(AppContext.BaseDirectory);
        while (dir is not null)
        {
            if (File.Exists(Path.Combine(dir.FullName, "Ploudrli.DeviceService.sln")))
                return dir.FullName;
            dir = dir.Parent;
        }
        throw new InvalidOperationException("Solution root was not found.");
    }

    private sealed class RecordingHandler(Func<Captured, HttpResponseMessage> next) : HttpMessageHandler
    {
        public Func<Captured, HttpResponseMessage> Next { get; set; } = next;

        protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
        {
            var body = request.Content is null ? "" : await request.Content.ReadAsStringAsync(cancellationToken);
            var headers = new HttpRequestMessage().Headers;
            foreach (var header in request.Headers)
                headers.TryAddWithoutValidation(header.Key, header.Value);
            return Next(new Captured(headers, body));
        }
    }

    private sealed record Captured(HttpHeaders Headers, string Body);
}
