"""Plugin registration, dependencies and lifecycle."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from leafish.core.bot import Leafish
    from leafish.plugins.base import Plugin

log = logging.getLogger("leafish.plugins")


class PluginManager:
    """Loads and manages plugins for a single bot."""

    def __init__(self, bot: Leafish) -> None:
        self._bot = bot
        self._plugins: dict[str, Plugin] = {}
        self._order: list[str] = []
        self._attached = False

    async def load(self, plugin: Plugin, **config: Any) -> Plugin:
        """Instantiate *plugin* (a Plugin subclass or instance) and load it."""
        if isinstance(plugin, type):
            instance = plugin(bot=self._bot, **config)
        else:
            instance = plugin
            instance.bot = self._bot
            instance.config.update(config)

        name = instance.name
        if name in self._plugins:
            raise ValueError(f"plugin {name!r} is already loaded")

        # Dependency check (ordering only; full topological sort can be
        # added when needed).
        for dep in instance.dependencies:
            if dep not in self._plugins:
                log.warning("Plugin %r depends on unloaded plugin %r", name, dep)

        if not self._attached:
            self._bot.on("*", self._dispatch)
            self._attached = True

        await instance.on_load()
        self._plugins[name] = instance
        self._order.append(name)
        return instance

    async def unload(self, name: str) -> None:
        plugin = self._plugins.pop(name, None)
        if plugin is None:
            return
        try:
            await plugin.on_unload()
        finally:
            self._order.remove(name)

    @property
    def loaded(self) -> list[str]:
        return list(self._order)

    async def _dispatch(self, name: str, *args: Any) -> None:
        for plugin_name in list(self._order):
            plugin = self._plugins.get(plugin_name)
            if plugin is None:
                continue
            try:
                method = getattr(type(plugin), f"on_{name}", None)
                if method is not None:
                    result = method(plugin, *args)
                else:
                    result = getattr(plugin, "on_event", lambda n, *a: None)(
                        name, *args
                    )
                if hasattr(result, "__await__"):
                    await result
            except Exception:
                log.exception("Plugin %r failed on event %r", plugin_name, name)

    async def unload_all(self) -> None:
        for name in list(self._order):
            await self.unload(name)
