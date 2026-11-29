"""Input validation helpers."""

from __future__ import annotations

import re

from leafish.core.exceptions import ConfigurationError

_USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{1,16}$")


def validate_username(username: str) -> str:
    if not _USERNAME_RE.match(username):
        raise ConfigurationError(f"invalid Minecraft username: {username!r}")
    return username


def validate_position(x: float, y: float, z: float) -> tuple[float, float, float]:
    for name, v in (("x", x), ("y", y), ("z", z)):
        if not isinstance(v, (int, float)) or v != v:  # NaN check
            raise ConfigurationError(f"{name} must be a number, got {v!r}")
    return (float(x), float(y), float(z))
