"""Base class for reusable behaviors."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from leafish.core.bot import Leafish


class Behavior:
    """A reusable unit of bot logic.

    Subclass and define ``async def on_<event>(self, *args)`` methods
    (e.g. ``on_spawn``, ``on_chat``) or override :meth:`on_event` to
    intercept every event. ``self.bot`` is set when attached.
    """

    def __init__(self, bot: Leafish | None = None, **config: Any) -> None:
        self.bot = bot
        self.config = config

    async def start(self) -> None:
        """Called when the behavior is attached to a running bot."""

    async def stop(self) -> None:
        """Called when the behavior is detached or the bot disconnects."""

    async def on_event(self, name: str, *args: Any) -> bool | None:
        """Generic hook invoked for every event.

        Return True to consume the event (prevents other behaviors and
        wildcard handlers from seeing it).
        """
        return None
