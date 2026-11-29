"""Behavior registration and lifecycle."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from leafish.behaviors.base import Behavior
    from leafish.core.bot import Leafish

log = logging.getLogger("leafish.behaviors")


class BehaviorManager:
    """Attaches :class:`Behavior` instances to a bot's event stream."""

    def __init__(self, bot: Leafish) -> None:
        self._bot = bot
        self._behaviors: list[Behavior] = []
        self._attached = False

    async def add(self, behavior: Behavior) -> None:
        if not self._attached:
            self._bot.on("*", self._dispatch)
            self._attached = True
        behavior.bot = self._bot
        self._behaviors.append(behavior)
        await behavior.start()

    async def remove(self, behavior: Behavior) -> None:
        if behavior in self._behaviors:
            self._behaviors.remove(behavior)
            await behavior.stop()

    async def _dispatch(self, name: str, *args: Any) -> None:
        for behavior in list(self._behaviors):
            try:
                method = getattr(type(behavior), f"on_{name}", None)
                if method is not None:
                    result = method(behavior, *args)
                else:
                    result = behavior.on_event(name, *args)
                if hasattr(result, "__await__"):
                    consumed = await result
                else:
                    consumed = result
                if consumed:
                    break
            except Exception:
                log.exception("Behavior %r failed on event %r", behavior, name)

    async def stop_all(self) -> None:
        for behavior in list(self._behaviors):
            try:
                await behavior.stop()
            except Exception:
                log.exception("Error stopping behavior %r", behavior)
        self._behaviors.clear()
