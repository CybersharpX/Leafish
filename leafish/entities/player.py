"""Local player state access."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from leafish.core.bot import Leafish


class LocalPlayer:
    """Live view of the bot's own player entity."""

    def __init__(self, bot: Leafish) -> None:
        self._bot = bot

    @property
    def _client(self):
        return self._bot._require_client()

    @property
    def position(self) -> tuple[float, float, float]:
        pos = self._client.get_position()
        return (pos[0], pos[1], pos[2]) if pos else (0.0, 0.0, 0.0)

    @property
    def rotation(self) -> tuple[float, float]:
        rot = self._client.get_rotation()
        return (rot[0], rot[1]) if rot else (0.0, 0.0)

    @property
    def health(self) -> float:
        return float(self._client.get_health())

    @property
    def food(self) -> int:
        return int(self._client.get_food())

    @property
    def game_mode(self) -> str:
        return str(self._client.get_game_mode())
