using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Ploudrli.DeviceService;

namespace Ploudrli.DeviceService.Tests;

public class ContractTests
{
    [Fact]
    public void Signature_matches_the_server_wire_without_a_trailing_line_break()
    {
        const string hash = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
        var raw = "ploudrli-device-job-v1\njob-1\nread_state\nstation-1\nDPM8000\nSYNTH-07\n"
            + hash + "\n2026-12-04T12:01:00Z";
        Assert.Equal(raw, JobSignature.Canonical("job-1", "read_state", "station-1", "DPM8000", "SYNTH-07", hash, "2026-12-04T12:01:00Z"));
        Assert.False(raw.EndsWith('\n'));
        var expected = Convert.ToHexString(HMACSHA256.HashData(Support.Key, Encoding.UTF8.GetBytes(raw))).ToLowerInvariant();
        Assert.Equal(expected, JobSignature.Sign(Support.Key, "job-1", "read_state", "station-1", "DPM8000", "SYNTH-07", hash, "2026-12-04T12:01:00Z"));
        var head = new JobHead
        {
            JobId = "job-1",
            Kind = "read_state",
            StationId = "station-1",
            DeviceType = "DPM8000",
            Serial = "SYNTH-07",
            PayloadSha256 = hash,
            ExpiresAt = "2026-12-04T12:01:00Z",
            Signature = expected
        };
        Assert.True(JobSignature.Verify(Support.Key, head, "station-1", Support.Now));
        Assert.False(JobSignature.Verify(Support.Key, head, "station-1", Support.Now.AddMinutes(2)));
        Assert.False(JobSignature.Verify(Support.Key, head, "station-2", Support.Now));
    }

    [Fact]
    public void Canonical_payload_sorts_keys_and_settings_reject_pin_and_out_of_range_values()
    {
        using var document = JsonDocument.Parse("{\"settings\":{\"power_saving\":{\"standby_after_minutes\":5}},\"desired_revision\":1}");
        Assert.Equal(
            "{\"desired_revision\":1,\"settings\":{\"power_saving\":{\"standby_after_minutes\":5}}}",
            CanonicalJson.Text(document.RootElement));
        Assert.Equal(5, DeviceSettings.Parse(JsonDocument.Parse("{\"power_saving\":{\"standby_after_minutes\":5}}").RootElement).StandbyAfterMinutes);
        Assert.Equal(60, DeviceSettings.Parse(JsonDocument.Parse("{\"power_saving\":{\"standby_after_minutes\":60}}").RootElement).StandbyAfterMinutes);
        Assert.Equal(
            "{\"author_list\":{\"authors\":[\"SYNTH-A\",\"SYNTH-B\"],\"default\":\"SYNTH-B\"}}",
            DeviceSettings.Parse(JsonDocument.Parse("{\"author_list\":{\"authors\":[\"SYNTH-B\",\"SYNTH-A\"],\"default\":\"SYNTH-B\"}}").RootElement).Canonical());
        foreach (var json in new[]
        {
            "{\"pin_lock\":{\"enabled\":true}}",
            "{\"recording_encryption\":{\"enabled\":false,\"password\":\"synthetic\"}}",
            "{\"power_saving\":{\"standby_after_minutes\":true}}",
            "{\"power_saving\":{\"standby_after_minutes\":999}}",
            "{\"power_saving\":{\"standby_after_minutes\":0}}",
            "{\"author_list\":{\"authors\":[\"SYNTH-A\"],\"default\":\"SYNTH-B\"}}"
        })
            Assert.Throws<SchemaException>(() => DeviceSettings.Parse(JsonDocument.Parse(json).RootElement));
        Assert.Throws<SchemaException>(() => CanonicalJson.ParseStrict("{\"a\":1,\"a\":2}"));
    }

    [Fact]
    public void Examples_keep_the_channel_shape_and_leave_out_a_pin()
    {
        var path = Path.Combine(AppContext.BaseDirectory, "contracts", "device-channel.examples.json");
        using var document = JsonDocument.Parse(File.ReadAllText(path));
        var root = document.RootElement;
        Assert.Equal("/api/clinic/v1/device-service", root.GetProperty("base_path").GetString());
        Assert.Equal("ploudrli-device-job-v1", root.GetProperty("signature_label").GetString());
        Assert.False(root.GetProperty("pin_in_contract").GetBoolean());
        Assert.True(root.GetProperty("automatic_on_connect").GetBoolean());
        var settings = root.GetProperty("settings_schema");
        Assert.False(SecretNames.ContainsPin(settings));
        var parsed = DeviceSettings.Parse(settings);
        Assert.Equal("SYNTH-A", parsed.DefaultAuthor);
        Assert.False(parsed.EncryptionEnabled);
        Assert.Equal(5, parsed.StandbyAfterMinutes);
        var paths = root.GetProperty("endpoints").EnumerateArray().Select(item => item.GetProperty("path").GetString()).ToArray();
        Assert.Contains("/states", paths);
        Assert.Contains("/jobs", paths);
        Assert.Contains("/jobs/job-1/claim", paths);
        Assert.Contains("/jobs/job-1/write-permit", paths);
        Assert.Contains("/jobs/job-1/result", paths);
        Assert.Contains("/firmware/pkg-1", paths);
        var endpoints = root.GetProperty("endpoints").EnumerateArray().ToDictionary(item => item.GetProperty("path").GetString()!);
        var summary = Assert.Single(JobSummary.ParseList(endpoints["/jobs"].GetProperty("response").GetRawText()));
        var claim = ClaimedJob.Parse(endpoints["/jobs/job-1/claim"].GetProperty("response").GetRawText());
        var permit = WritePermit.Parse(endpoints["/jobs/job-1/write-permit"].GetProperty("response").GetRawText());
        Assert.Equal(summary.JobId, claim.Head.JobId);
        Assert.Equal(summary.PayloadSha256, CanonicalJson.Sha256(claim.Payload));
        Assert.Equal(claim.LeaseUntil, permit.LeaseUntil);
    }
}
