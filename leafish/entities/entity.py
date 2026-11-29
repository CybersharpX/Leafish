"""Entity wrapper around a native entity snapshot."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from leafish.core.bot import Leafish


class Entity:
    """A snapshot view of an entity in the world.

    Snapshots are point-in-time; call :meth:`World.get_entities` again
    for fresh data.
    """

    __slots__ = ("_bot", "_snapshot")

    def __init__(self, bot: Leafish, snapshot: Any) -> None:
        self._bot = bot
        self._snapshot = snapshot

    @property
    def id(self) -> int:
        return int(self._snapshot.id)

    @property
    def name(self) -> str:
        """Entity type/name reported by the engine (e.g. ``minecraft:zombie``)."""
        return str(self._snapshot.name)

    @property
    def position(self) -> tuple[float, float, float]:
        s = self._snapshot
        return (float(s.x), float(s.y), float(s.z))

    @property
    def x(self) -> float:
        return self.position[0]

    @property
    def y(self) -> float:
        return self.position[1]

    @property
    def z(self) -> float:
        return self.position[2]

    @property
    def is_local_player(self) -> bool:
        return bool(self._snapshot.is_local_player)

    @property
    def is_player(self) -> bool:
        return self.name.endswith(":player") or self.is_local_player

    def __repr__(self) -> str:
        return f"Entity({self.name!r}, id={self.id}, pos={self.position})"
