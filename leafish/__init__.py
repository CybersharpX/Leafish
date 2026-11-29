"""Leafish - a Pythonic Minecraft bot framework powered by Botcraft."""

from leafish.behaviors import Behavior
from leafish.core.bot import Leafish
from leafish.core.exceptions import (
    ActionFailedError,
    AlreadyConnectedError,
    ConfigurationError,
    LeafishError,
    NavigationError,
    NotConnectedError,
)
from leafish.core.exceptions import (
    ConnectionError as LeafishConnectionError,
)
from leafish.core.exceptions import (
    TimeoutError as LeafishTimeoutError,
)
from leafish.core.manager import BotManager
from leafish.plugins import Plugin

__version__ = "0.1.0"

__all__ = [
    "ActionFailedError",
    "AlreadyConnectedError",
    "Behavior",
    "BotManager",
    "ConfigurationError",
    "Leafish",
    "LeafishConnectionError",
    "LeafishError",
    "LeafishTimeoutError",
    "NavigationError",
    "NotConnectedError",
    "Plugin",
]
