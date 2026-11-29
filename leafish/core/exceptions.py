"""Leafish exception hierarchy."""

from __future__ import annotations


class LeafishError(Exception):
    """Base class for all Leafish errors."""


class ConfigurationError(LeafishError):
    """Invalid bot configuration (bad host, port, auth mode, ...)."""


class NotConnectedError(LeafishError):
    """The operation requires an active connection."""


class AlreadyConnectedError(LeafishError):
    """The bot is already connected or connecting."""


class ConnectionError(LeafishError):
    """The connection to the server failed or was lost."""


class ActionFailedError(LeafishError):
    """A bot action (dig, place, goto, ...) did not complete successfully."""


class NavigationError(ActionFailedError):
    """Navigation to a destination failed or timed out."""


class TimeoutError(LeafishError):
    """An operation timed out."""
