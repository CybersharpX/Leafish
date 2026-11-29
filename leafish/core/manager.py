"""BotManager: coordinate multiple independent bots."""

from __future__ import annotations

import asyncio
import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from leafish.core.bot import Leafish

log = logging.getLogger("leafish.manager")


class BotManager:
    """Manage a group of bots with bulk lifecycle operations."""

    def __init__(self) -> None:
        self._bots: list[Leafish] = []
        self._lock = asyncio.Lock()

    def add(self, bot: Leafish) -> None:
        if bot in self._bots:
            raise ValueError("bot is already managed")
        self._bots.append(bot)

    def remove(self, bot: Leafish) -> None:
        if bot in self._bots:
            self._bots.remove(bot)

    @property
    def bots(self) -> list[Leafish]:
        return list(self._bots)

    @property
    def connected(self) -> list[Leafish]:
        return [b for b in self._bots if b.connected]

    async def wait_until_all_disconnected(self) -> None:
        """Wait until every managed bot has disconnected."""
        await asyncio.gather(*(b.wait_until_disconnected() for b in self._bots))

    async def disconnect_all(self) -> None:
        """Disconnect all bots concurrently; failures are isolated."""
        results = await asyncio.gather(
            *(b.disconnect() for b in self._bots), return_exceptions=True
        )
        for bot, result in zip(self._bots, results, strict=True):
            if isinstance(result, Exception):
                log.warning("Error disconnecting %r: %s", bot, result)

    async def __aenter__(self) -> BotManager:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.disconnect_all()
