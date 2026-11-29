"""Movement helpers: jump, sneak/sprint toggles, look."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from leafish.core.bot import Leafish

_TICK_SECONDS = 0.05  # Minecraft tick = 50 ms; inputs reset every tick.


class MovementController:
    """Direct movement control layered on the native input setters."""

    def __init__(self, bot: Leafish) -> None:
        self._bot = bot
        self._hold_tasks: dict[str, asyncio.Task] = {}

    @property
    def _client(self) -> Any:
        return self._bot._require_client()

    async def jump(self) -> None:
        """Perform a single jump."""
        await self._bot._call_native_threadsafe(self._client.set_input_jump, True)
        await asyncio.sleep(_TICK_SECONDS * 2)
        await self._bot._call_native_threadsafe(self._client.set_input_jump, False)

    async def look_at(self, x: float, y: float, z: float) -> bool:
        """Rotate the bot to look at a world position."""
        return await self._bot._run_action(
            self._client.look_at, x, y, z, action="look_at", timeout=5.0
        )

    async def set_sneak(self, enabled: bool) -> None:
        await self._set_hold("sneak", enabled, self._client.set_input_sneak)

    async def set_sprint(self, enabled: bool) -> None:
        await self._set_hold("sprint", enabled, self._client.set_input_sprint)

    async def _set_hold(self, name: str, enabled: bool, setter: Any) -> None:
        task = self._hold_tasks.get(name)
        if enabled:
            if task is None or task.done():
                self._hold_tasks[name] = asyncio.ensure_future(self._hold_loop(setter))
        else:
            if task is not None:
                task.cancel()
                self._hold_tasks.pop(name, None)
            await self._bot._call_native_threadsafe(setter, False)

    async def _hold_loop(self, setter: Any) -> None:
        try:
            while True:
                await self._bot._call_native_threadsafe(setter, True)
                await asyncio.sleep(_TICK_SECONDS)
        except asyncio.CancelledError:
            await self._bot._call_native_threadsafe(setter, False)
            raise
