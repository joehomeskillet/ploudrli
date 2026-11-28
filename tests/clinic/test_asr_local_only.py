"""
Tests for local-only ASR base URL validation (WP RM-cloud-asr, SA-24: unconditional).
"""

import pytest

from src.services.transcription.exceptions import ConfigurationError
from src.services.transcription.local_only import is_local_base_url, validate_clinic_base_url
from src.services.transcription.connectors.openai_whisper import OpenAIWhisperConnector


class TestIsLocalBaseUrl:
    """Test pure function is_local_base_url."""

    @pytest.mark.parametrize(
        "url",
        [
            "http://localhost:8000",
            "http://localhost:8000/v1",
            "https://localhost/v1",
            "http://127.0.0.1:8000",
            "http://127.0.0.1:8000/v1",
            "http://127.0.0.2:9000",
            "http://127.128.0.1:8000",
            "http://[::1]:8000",
            "http://[::1]:8000/v1",
            "localhost:8000",
            "127.0.0.1:8000",
        ],
    )
    def test_loopback_urls_accepted(self, url):
        assert is_local_base_url(url) is True

    @pytest.mark.parametrize(
        "url",
        [
            "http://10.0.0.1:8000",
            "http://10.254.1.100:9000/v1",
            "http://172.16.0.1:8000",
            "http://172.20.0.5:8000/v1",
            "http://172.31.255.254:8000",
            "http://192.168.1.1:8000",
            "http://192.168.100.50:8000/v1",
            "http://169.254.1.1:8000",
            "http://[fd00::1]:8000",
            "http://[fd12:3456:789a:1::1]:8000/v1",
            "http://[fc00::1]:8000",
            "http://[fe80::1]:8000",
        ],
    )
    def test_rfc1918_and_ula_private_ips_accepted(self, url):
        assert is_local_base_url(url) is True

    @pytest.mark.parametrize(
        "url",
        [
            "http://speaches:8000",
            "http://speaches:8000/v1",
            "http://whisper:9000",
            "http://asr-service:8000",
            "http://local_whisper:8000/v1",
            "http://speaches.local:8000",
            "http://speaches.internal:8000",
            "http://speaches.lan:8000",
            "http://speaches.localhost:8000",
        ],
    )
    def test_single_label_and_local_hostnames_accepted(self, url):
        assert is_local_base_url(url) is True

    @pytest.mark.parametrize(
        "url",
        [
            "https://api.openai.com",
            "https://api.openai.com/v1",
            "https://api.mistral.ai",
            "https://api.assemblyai.com",
            "https://example.com/v1",
            "http://speaches.example.com:8000",
            "http://asr.company.org:9000",
            "http://1.1.1.1:8000",
            "http://8.8.8.8:8000",
            "http://93.184.216.34:8000",
            "http://[2001:4860:4860::8888]:8000",
            "",
            "   ",
            None,
        ],
    )
    def test_public_urls_and_invalids_rejected(self, url):
        assert is_local_base_url(url) is False


REJECTED = "local or private service"
MODES = ("unset", "0", "1")


def _set_mode(monkeypatch, mode):
    """The local-only rule holds whatever the retired CLINIC_MODE variable says."""
    if mode == "unset":
        monkeypatch.delenv("CLINIC_MODE", raising=False)
    else:
        monkeypatch.setenv("CLINIC_MODE", mode)


@pytest.mark.parametrize("mode", MODES)
class TestValidateClinicBaseUrl:
    """validate_clinic_base_url is unconditional."""

    def test_allows_local_url(self, monkeypatch, mode):
        _set_mode(monkeypatch, mode)
        validate_clinic_base_url("http://127.0.0.1:8000/v1")
        validate_clinic_base_url("http://speaches:8000/v1")
        validate_clinic_base_url("http://10.0.0.5:8000")
        validate_clinic_base_url("http://[::1]:8000/v1")
        validate_clinic_base_url("https://asr.internal/v1")

    def test_fails_closed_on_public_url(self, monkeypatch, mode):
        _set_mode(monkeypatch, mode)
        with pytest.raises(ConfigurationError, match=REJECTED):
            validate_clinic_base_url("https://api.openai.com/v1")
        with pytest.raises(ConfigurationError, match=REJECTED):
            validate_clinic_base_url("http://8.8.8.8:8000/v1")

    def test_fails_closed_on_none_or_empty(self, monkeypatch, mode):
        _set_mode(monkeypatch, mode)
        with pytest.raises(ConfigurationError, match=REJECTED):
            validate_clinic_base_url(None)
        with pytest.raises(ConfigurationError, match=REJECTED):
            validate_clinic_base_url("")

    def test_fails_closed_on_malformed_or_non_http(self, monkeypatch, mode):
        _set_mode(monkeypatch, mode)
        for url in (
            "speaches:8000", "ftp://127.0.0.1/v1", "file:///tmp/asr", "http://[::1",
            "http://localhost:invalid", "http://localhost:65536", "http://spe aches:8000",
        ):
            with pytest.raises(ConfigurationError, match=REJECTED):
                validate_clinic_base_url(url)

    def test_error_does_not_echo_credentials(self, monkeypatch, mode):
        _set_mode(monkeypatch, mode)
        with pytest.raises(ConfigurationError) as info:
            validate_clinic_base_url("https://user:s3cret@api.openai.com/v1")
        assert "s3cret" not in str(info.value)


@pytest.mark.parametrize("mode", MODES)
class TestOpenAIWhisperConnectorClinicGuard:
    """OpenAIWhisperConnector only accepts a local base URL."""

    def test_initialization_with_local_url(self, monkeypatch, mode):
        _set_mode(monkeypatch, mode)
        connector = OpenAIWhisperConnector({
            "api_key": "dummy-key",
            "base_url": "http://127.0.0.1:8000/v1",
        })
        assert connector is not None
        assert connector.model == "whisper-1"

    def test_initialization_with_single_label_url(self, monkeypatch, mode):
        _set_mode(monkeypatch, mode)
        connector = OpenAIWhisperConnector({
            "api_key": "dummy-key",
            "base_url": "http://speaches:8000/v1",
        })
        assert connector is not None

    def test_initialization_fails_closed_on_public_url(self, monkeypatch, mode):
        _set_mode(monkeypatch, mode)
        with pytest.raises(ConfigurationError, match=REJECTED):
            OpenAIWhisperConnector({
                "api_key": "dummy-key",
                "base_url": "https://api.openai.com/v1",
            })

    def test_initialization_fails_closed_without_base_url(self, monkeypatch, mode):
        _set_mode(monkeypatch, mode)
        with pytest.raises(ConfigurationError, match=REJECTED):
            OpenAIWhisperConnector({
                "api_key": "dummy-key",
            })

    def test_schema_requires_base_url(self, monkeypatch, mode):
        _set_mode(monkeypatch, mode)
        assert "base_url" in OpenAIWhisperConnector.get_config_schema()["required"]


@pytest.mark.parametrize("mode", MODES)
class TestAsrEndpointConnectorClinicGuard:
    """The ASR webservice connector and its persisted-URL cancel are local-only."""

    def test_local_url_accepted(self, monkeypatch, mode):
        from src.services.transcription.connectors.asr_endpoint import ASREndpointConnector
        _set_mode(monkeypatch, mode)
        assert ASREndpointConnector({"base_url": "http://whisperx:9000"}) is not None

    def test_public_url_rejected(self, monkeypatch, mode):
        from src.services.transcription.connectors.asr_endpoint import ASREndpointConnector
        _set_mode(monkeypatch, mode)
        with pytest.raises(ConfigurationError, match=REJECTED):
            ASREndpointConnector({"base_url": "https://asr.example.com"})

    def test_cancel_refuses_public_persisted_url_before_io(self, monkeypatch, mode):
        from src.services.transcription.connectors import asr_endpoint
        _set_mode(monkeypatch, mode)

        def no_io(*args, **kwargs):
            raise AssertionError("no HTTP client may be built for a public URL")

        monkeypatch.setattr(asr_endpoint.httpx, "Client", no_io)
        assert asr_endpoint.cancel_remote_job("https://asr.example.com", "a" * 32) is False


@pytest.mark.parametrize("legacy_switch", ("true", "false"))
def test_startup_fails_on_public_asr_even_with_legacy_switch(monkeypatch, legacy_switch):
    from flask import Flask
    from src.config import app_config

    monkeypatch.setenv("USE_NEW_TRANSCRIPTION_ARCHITECTURE", legacy_switch)
    monkeypatch.setenv("USE_ASR_ENDPOINT", "false")
    monkeypatch.setenv("TRANSCRIPTION_CONNECTOR", "openai_whisper")
    monkeypatch.setenv("TRANSCRIPTION_API_KEY", "test-key")
    monkeypatch.setenv("TRANSCRIPTION_BASE_URL", "https://asr.example.com/v1")
    monkeypatch.setattr(app_config, "USE_NEW_TRANSCRIPTION_ARCHITECTURE", legacy_switch == "true")
    with pytest.raises(ConfigurationError, match=REJECTED):
        app_config.initialize_config(Flask(__name__))
