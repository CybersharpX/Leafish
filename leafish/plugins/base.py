"""Base class for plugins."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from leafish.core.bot import Leafish


class Plugin:
    """A bot plugin with an explicit lifecycle.

    Plugins receive ``on_load``/``on_unload`` and may define
    ``on_<event>`` handlers like behaviors, but are managed by the
    :class:`PluginManager` and support dependency ordering via
    :meth:`dependencies`.
    """

    name: str = "plugin"
    version: str = "0.0.0"
    dependencies: tuple[str, ...] = ()

    def __init__(self, bot: Leafish | None = None, **config: Any) -> None:
        self.bot = bot
        self.config = config

    async def on_load(self) -> None:
        """Called after the plugin is attached to a bot."""

    async def on_unload(self) -> None:
        """Called before the plugin is detached."""
