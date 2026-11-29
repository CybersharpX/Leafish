# World

```python
block = await bot.world.get_block(x, y, z)   # Block | None
loaded = await bot.world.is_loaded(x, y, z)
entities = await bot.world.get_entities()
players = await bot.world.get_players()      # [(uuid, name)]
bot.world.dimension                        # e.g. minecraft:overworld
bot.world.day_time                         # ticks
```

`Block` exposes `name` (e.g. `minecraft:stone`), `blockstate_id`,
`position`. Unloaded positions return `None` — never fabricated.

Events: `block_update`, `blocks_update`, `chunk_loaded`.
