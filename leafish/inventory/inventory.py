"""Inventory and item access."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from leafish.utils.logging import get_logger

if TYPE_CHECKING:
    from leafish.core.bot import Leafish

log = get_logger(__name__)


@dataclass(slots=True, frozen=True)
class ItemStack:
    """An item stack in an inventory slot."""

    slot: int
    name: str
    count: int
    item_id: int

    def __repr__(self) -> str:
        return f"ItemStack({self.name!r} x{self.count} @slot {self.slot})"


class Inventory:
    """High-level inventory operations backed by the native client."""

    def __init__(self, bot: Leafish) -> None:
        self._bot = bot

    @property
    def _client(self) -> Any:
        return self._bot._require_client()

    async def get_items(self) -> list[ItemStack]:
        """Return all non-empty slots of the player inventory."""
        rows = await self._bot._call_native(self._client.get_inventory_items)
        return [
            ItemStack(slot=int(r[0]), name=r[1], count=int(r[2]), item_id=int(r[3]))
            for r in rows
        ]

    async def find_item(self, name: str) -> ItemStack | None:
        """Find the first stack whose name contains *name* (case-insensitive)."""
        needle = name.lower()
        for item in await self.get_items():
            if needle in item.name.lower():
                return item
        return None

    async def equip(self, item_name: str) -> bool:
        """Equip *item_name* into the main hand. Returns True on success."""
        return await self._bot._run_action(
            self._client.equip_item, item_name, action="equip", timeout=15.0
        )

    async def select_hotbar_slot(self, index: int) -> bool:
        """Select hotbar slot 0-8."""
        if not 0 <= index <= 8:
            raise ValueError("hotbar index must be in 0..8")
        return await self._bot._run_action(
            self._client.select_hotbar_slot,
            index,
            action="select_hotbar_slot",
            timeout=5.0,
        )

    @property
    def selected_hotbar_slot(self) -> int:
        return self._client.get_selected_hotbar_slot()
