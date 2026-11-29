# Entities

```python
for e in await bot.world.get_entities():
    print(e.name, e.position, e.id)
```

`Entity` is a point-in-time snapshot: `id`, `name` (type name),
`position`, `is_local_player`, `is_player`. Re-query for fresh data.

Events: `entity_spawn(entity_id, entity_type)`, `entity_despawn(entity_id)`.

Interactions: `bot.interact(entity)`, `bot.attack(entity)`.
