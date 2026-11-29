# Movement

## Direct controls

```python
await bot.jump()
await bot.look_at(x, y, z)
await bot.movement.set_sneak(True)   # held until set_sneak(False)
await bot.movement.set_sprint(True)
```

`set_sneak`/`set_sprint` re-assert the input every tick because
Botcraft's physics thread resets inputs each tick.

## Walking

`bot.move_to(x, y, z, timeout=...)` pathfinds via `navigator.goto`.
There is no raw "walk forward" API in v1 — use `navigator.goto` for
reliable movement or behaviour trees (not yet exposed).
