# Multiple bots

```python
from leafish import BotManager, Leafish

manager = BotManager()
bot1 = await Leafish.create_bot(host="localhost", username="BotOne")
bot2 = await Leafish.create_bot(host="localhost", username="BotTwo")
manager.add(bot1)
manager.add(bot2)

await manager.wait_until_all_disconnected()
# or: await manager.disconnect_all()
```

Each bot owns its connection, event dispatcher and native client —
failures are isolated. Bots may share a world only via future
`World(is_shared)` support (not enabled in v1).
