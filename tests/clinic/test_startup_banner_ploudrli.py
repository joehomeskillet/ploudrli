"""QA-01 finding 4: the server start-up log names Ploudrli, not Speakr."""

import logging

import pytest
from flask import Flask

from src.config import app_config
from src.services.transcription.exceptions import ConfigurationError


def test_startup_banner_names_ploudrli(monkeypatch, caplog):
    monkeypatch.setattr(app_config, "get_version", lambda: "v9.9.9")

    def stop_after_banner():
        raise ConfigurationError("stop after the banner")

    monkeypatch.setattr("src.services.transcription.get_registry", stop_after_banner)
    app = Flask("ploudrli_banner_test")
    with caplog.at_level(logging.INFO, logger=app.logger.name):
        with pytest.raises(ConfigurationError, match="stop after the banner"):
            app_config.initialize_config(app)

    messages = [record.getMessage() for record in caplog.records]
    assert "=== Ploudrli v9.9.9 Starting Up ===" in messages
    assert not any("Speakr" in message and "Starting Up" in message for message in messages)
