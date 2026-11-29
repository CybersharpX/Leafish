"""Block representation."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class Block:
    """A block in the world.

    ``name`` is the namespaced block id (e.g. ``"minecraft:stone"``),
    ``blockstate_id`` the numeric blockstate id used by the protocol.
    """

    name: str
    blockstate_id: int
    x: int
    y: int
    z: int

    @property
    def position(self) -> tuple[int, int, int]:
        return (self.x, self.y, self.z)

    def __repr__(self) -> str:
        return f"Block({self.name!r} at {self.position})"
