"""Explicit bot lifecycle states."""

from __future__ import annotations

from enum import Enum


class BotState(Enum):
    """Lifecycle states of a Leafish bot.

    Transitions:
        CREATED -> CONNECTING -> CONNECTED -> SPAWNED -> DISCONNECTING -> DISCONNECTED
        CONNECTING/CONNECTED/SPAWNED -> FAILED (on error)
        SPAWNED -> DISCONNECTED (server disconnect, wait_until_disconnected returns)
    """

    CREATED = "created"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    SPAWNED = "spawned"
    DISCONNECTING = "disconnecting"
    DISCONNECTED = "disconnected"
    FAILED = "failed"
