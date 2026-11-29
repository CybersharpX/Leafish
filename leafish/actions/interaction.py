"""Entity/block interaction and world-editing actions."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from leafish.core.exceptions import ActionFailedError

if TYPE_CHECKING:
    from leafish.core.bot import Leafish
    from leafish.entities.entity import Entity
    from leafish.world.blocks import Block


class InteractionController:
    """Chat, digging, placing, attacking and entity interaction."""

    def __init__(self, bot: Leafish) -> None:
        self._bot = bot

    @property
    def _client(self) -> Any:
        return self._bot._require_client()

    async def chat(self, message: str) -> bool:
        """Send a chat message. Returns True if sent."""
        return await self._bot._run_action(
            self._client.say, message, action="chat", timeout=10.0
        )

    async def send_command(self, command: str) -> bool:
        """Send a slash command (without leading '/')."""
        return await self._bot._run_action(
            self._client.send_command, command, action="command", timeout=10.0
        )

    async def dig(
        self, block: Block | tuple[int, int, int], timeout: float = 10.0
    ) -> bool:
        """Dig the block at the given position (pathfinds if needed)."""
        pos = block.position if isinstance(block, Block) else block
        return await self._bot._run_action(
            self._client.dig, *pos, timeout=timeout, action="dig"
        )

    async def place_block(
        self,
        item_name: str,
        position: tuple[int, int, int] | Block,
        timeout: float = 10.0,
    ) -> bool:
        """Place *item_name* at *position*."""
        pos = position.position if isinstance(position, Block) else position
        return await self._bot._run_action(
            self._client.place_block,
            item_name,
            *pos,
            timeout=timeout,
            action="place_block",
        )

    async def interact(self, entity: Entity | int, timeout: float = 15.0) -> bool:
        """Interact with an entity (right-click)."""
        entity_id = entity.id if isinstance(entity, Entity) else entity
        return await self._bot._run_action(
            self._client.interact_entity, entity_id, action="interact", timeout=timeout
        )

    async def attack(self, entity: Entity | int) -> bool:
        """Attack an entity once."""
        entity_id = entity.id if isinstance(entity, Entity) else entity
        return await self._bot._run_action(
            self._client.attack_entity, entity_id, action="attack", timeout=5.0
        )

    async def use_item(self) -> bool:
        """Use the item currently in hand (e.g. eat, throw)."""
        raise ActionFailedError("use_item is not yet implemented in the native bridge")

    async def respawn(self) -> None:
        """Request respawn (e.g. after death)."""
        await self._bot._call_native_threadsafe(self._client.respawn)
