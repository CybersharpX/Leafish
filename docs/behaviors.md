# Behaviors

```python
from leafish import Behavior, Leafish


class GreetingBehavior(Behavior):
    async def on_spawn(self):
        await self.bot.chat("Hello!")

    async def on_chat(self, username, message):
        if message == "!hello":
            await self.bot.chat(f"Hello, {username}!")


bot = await Leafish.create_bot(host="localhost", username="Bot")
await bot.behaviors.add(GreetingBehavior())
```

- Define `async def on_<event>(self, *args)` for specific events or
  override `on_event(name, *args)` for everything.
- `start()`/`stop()` lifecycle hooks; `self.config` holds kwargs.
- Behavior failures are logged and isolated.
