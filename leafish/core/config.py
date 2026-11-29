"""Bot configuration."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Literal

AuthMode = Literal["offline", "microsoft", "token"]


@dataclass(slots=True)
class BotConfig:
    """Immutable-ish configuration for a single bot instance."""

    host: str = "localhost"
    port: int = 25565
    username: str | None = None
    auth: AuthMode = "offline"
    minecraft_token: str | None = None
    microsoft_cache_key: str = ""
    connect_timeout: float = 30.0
    log_level: int | str = logging.INFO
    auto_respawn: bool = True
    extra: dict = field(default_factory=dict)

    def validate(self) -> None:
        from leafish.core.exceptions import ConfigurationError

        if not self.host or not isinstance(self.host, str):
            raise ConfigurationError("host must be a non-empty string")
        if not (0 < self.port < 65536):
            raise ConfigurationError(f"port must be in 1..65535, got {self.port}")
        if self.auth == "offline" and not self.username:
            raise ConfigurationError("username is required for offline auth")
        if self.auth == "token" and not self.minecraft_token:
            raise ConfigurationError("minecraft_token is required for token auth")
        if self.connect_timeout <= 0:
            raise ConfigurationError("connect_timeout must be positive")
        if isinstance(self.log_level, str):
            level = logging.getLevelName(self.log_level.upper())
            if not isinstance(level, int):
                raise ConfigurationError(f"invalid log_level: {self.log_level!r}")
            self.log_level = level
