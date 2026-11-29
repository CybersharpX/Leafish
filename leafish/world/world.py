"""High-level world access."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from leafish.utils.logging import get_logger
from leafish.world.blocks import Block

if TYPE_CHECKING:
    from leafish.core.bot import Leafish
    from leafish.entities.entity import Entity

log = get_logger(__name__)


class World:
    """Read-only view of the bot's loaded world."""

    def __init__(self, bot: Leafish) -> None:
        self._bot = bot

    @property
    def _client(self) -> Any:
        return self._bot._require_client()

    async def get_block(self, x: int, y: int, z: int) -> Block | None:
        """Return the block at ``(x, y, z)`` or None if not loaded."""
        result = await self._bot._call_native(self._client.get_block_name, x, y, z)
        if not result:
            return None
        name, blockstate_id = result[0], int(result[1])
        return Block(name=name, blockstate_id=blockstate_id, x=x, y=y, z=z)

    async def is_loaded(self, x: int, y: int, z: int) -> bool:
        """Check whether the chunk containing the position is loaded."""
        return bool(await self._bot._call_native(self._client.is_block_loaded, x, y, z))

    async def get_entities(self) -> list[Entity]:
        """Return all entities currently tracked by the client."""
        from leafish.entities.entity import Entity

        snapshots = await self._bot._call_native(self._client.get_entities)
        return [Entity(self._bot, s) for s in snapshots]

    async def get_players(self) -> list[tuple[str, str]]:
        """Return ``(uuid, name)`` pairs from the server tab list."""
        return await self._bot._call_native(self._client.get_online_players)

    @property
    def dimension(self) -> str:
        return self._client.get_dimension()

    @property
    def day_time(self) -> int:
        return self._client.get_day_time()

    async def raycast(self, origin, direction, max_distance: float = 6.0):
        """Placeholder-free raycast is not yet exposed by the bridge."""
        raise NotImplementedError(
            "World.raycast is not yet implemented in the native bridge"
        )
