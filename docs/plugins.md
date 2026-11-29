# Plugins

```python
from leafish import Leafish
from leafish.plugins import Plugin


class AfkPlugin(Plugin):
    name = "afk"
    version = "1.0.0"
    dependencies = ()

    async def on_load(self): ...
    async def on_unload(self): ...
    async def on_chat(self, username, message): ...


await bot.plugins.load(AfkPlugin)
await bot.plugins.load(AfkPlugin, some_option=1)   # or an instance
await bot.plugins.unload("afk")
```

Plugins support `on_load`/`on_unload`, `on_<event>` handlers,
`dependencies` (ordering hints) and per-plugin `config`.
