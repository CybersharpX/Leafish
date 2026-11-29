"""Pathfinding-based navigation."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, Any

from leafish.core.exceptions import NavigationError, NotConnectedError
from leafish.utils.logging import get_logger

if TYPE_CHECKING:
    from leafish.core.bot import Leafish

log = get_logger(__name__)


class Navigator:
    """Coordinate-based navigation using Botcraft's pathfinder.

    ``goto`` blocks a worker thread while the native behaviour-tree
    task runs; the asyncio call waits with a timeout and can be
    cancelled (the native task keeps running until its own timeout —
    call :meth:`cancel` is not separately supported in v1).
    """

    def __init__(self, bot: Leafish) -> None:
        self._bot = bot
        self._current_task: asyncio.Task | None = None

    @property
    def _client(self) -> Any:
        return self._bot._require_client()

    async def goto(
        self,
        x: float,
        y: float,
        z: float,
        *,
        tolerance: int = 1,
        timeout: float = 30.0,
        allow_jump: bool = True,
        sprint: bool = True,
    ) -> bool:
        """Pathfind to ``(x, y, z)``.

        Returns True when the destination is reached within *tolerance*
        blocks. Raises :class:`NavigationError` on failure or timeout.
        """
        if self._bot.state.name in ("DISCONNECTED", "FAILED", "DISCONNECTING"):
            raise NotConnectedError("bot is not connected")

        xi, yi, zi = round(x), round(y), round(z)
        timeout_ms = max(1, round(timeout * 1000))

        task = asyncio.ensure_future(
            self._run_goto(xi, yi, zi, tolerance, timeout_ms, allow_jump, sprint)
        )
        self._current_task = task
        try:
            ok = await asyncio.wait_for(asyncio.shield(task), timeout=timeout + 5.0)
        except asyncio.TimeoutError:
            raise NavigationError(
                f"navigation to ({xi}, {yi}, {zi}) timed out after {timeout}s"
            ) from None
        finally:
            if self._current_task is task:
                self._current_task = None

        if not ok:
            raise NavigationError(
                f"navigation to ({xi}, {yi}, {zi}) failed " f"(tolerance={tolerance})"
            )
        return True

    async def _run_goto(
        self, x, y, z, tolerance, timeout_ms, allow_jump, sprint
    ) -> bool:
        try:
            return await self._bot._run_action(
                self._client.goto,
                x,
                y,
                z,
                tolerance,
                timeout_ms,
                allow_jump,
                sprint,
                action="goto",
                timeout=None,
            )
        except NotConnectedError:
            raise
        except Exception as exc:
            log.debug("goto failed: %s", exc)
            return False

    async def follow(self, name: str, *, timeout: float = 60.0) -> bool:
        """Follow a player by name until timeout or disconnect.

        Continuously re-paths to the player's current position.
        """
        interval = 2.0
        deadline = asyncio.get_running_loop().time() + timeout
        while asyncio.get_running_loop().time() < deadline:
            players = await self._bot.world.get_players()
            target = next((p for p in players if p[1].lower() == name.lower()), None)
            if target is None:
                raise NavigationError(f"player {name!r} not found in tab list")
            entities = await self._bot.world.get_entities()
            ent = next(
                (
                    e
                    for e in entities
                    if e.name.endswith(":player") and not e.is_local_player
                ),
                None,
            )
            # Position of remote players is tracked via entity snapshots;
            # match by name if available, else use nearest player entity.
            candidates = [e for e in entities if not e.is_local_player]
            if candidates:
                ent = min(
                    candidates,
                    key=lambda e: sum(
                        (a - b) ** 2
                        for a, b in zip(e.position, self._bot.position, strict=True)
                    ),
                )
            if ent is None:
                await asyncio.sleep(interval)
                continue
            ex, ey, ez = ent.position
            try:
                await self.goto(
                    ex,
                    ey,
                    ez,
                    tolerance=2,
                    timeout=min(
                        10.0, max(1.0, deadline - asyncio.get_running_loop().time())
                    ),
                )
            except NavigationError:
                pass
            await asyncio.sleep(interval)
        return False
