# Quick start

The canonical example:

```python
import asyncio
from leafish import Leafish


async def main():
    bot = await Leafish.create_bot(
        host="localhost",
        port=25565,
        username="Leafish",
    )

    @bot.on("spawn")
    async def on_spawn():
        print("Leafish joined the world!")

    @bot.on("chat")
    async def on_chat(username, message):
        print(f"<{username}> {message}")

    await bot.wait_until_disconnected()


asyncio.run(main())
```

`create_bot` resolves once the login sequence completes. Use
`await bot.wait_until_spawned()` if you need the `spawn` event first.

## More

- `examples/` — runnable bots for every subsystem
- [Events](events.md) — full event list and signatures
- [API reference](api-reference.md) — every public method
