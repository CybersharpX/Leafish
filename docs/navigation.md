# Navigation

```python
await bot.navigator.goto(100, 64, 100, tolerance=2, timeout=30)
await bot.navigator.follow("Steve", timeout=60)
```

- `goto` uses Botcraft's `GoTo` behaviour task: A* pathfinding over the
  loaded world with obstacle awareness, jumping and sprinting.
- `tolerance` is the accepted distance (blocks) to the goal.
- `timeout` raises `NavigationError` on expiry; the underlying native
  task also has its own timeout.
- Only one blocking action may run per bot; calls are serialized.

`follow(name)` re-paths to a player's position every 2 s until timeout.
