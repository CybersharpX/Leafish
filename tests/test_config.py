import pytest

from leafish.core.config import BotConfig
from leafish.core.exceptions import ConfigurationError


def test_valid_offline_config():
    cfg = BotConfig(host="localhost", port=25565, username="Steve")
    cfg.validate()


def test_missing_username_offline():
    with pytest.raises(ConfigurationError):
        BotConfig(host="localhost", username=None).validate()


def test_bad_port():
    with pytest.raises(ConfigurationError):
        BotConfig(host="localhost", port=0, username="x").validate()
    with pytest.raises(ConfigurationError):
        BotConfig(host="localhost", port=70000, username="x").validate()


def test_token_auth_requires_token():
    with pytest.raises(ConfigurationError):
        BotConfig(auth="token", username=None).validate()


def test_log_level_string():
    cfg = BotConfig(username="x", log_level="debug")
    cfg.validate()
    import logging

    assert cfg.log_level == logging.DEBUG
