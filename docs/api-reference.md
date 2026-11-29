# API reference

## `Leafish`

### `await Leafish.create_bot(host, port, username, *, auth, ...)`

| Param | Default | Description |
|---|---|---|
| host | `"localhost"` | server host |
| port | `25565` | server port |
| username | `None` | offline-mode name (required for `auth="offline"`) |
| auth | `"offline"` | `offline` / `microsoft` / `token` |
| minecraft_token | `None` | token for `auth="token"` |
| microsoft_cache_key | `""` | MS auth cache key |
| connect_timeout | `30.0` | seconds |
| log_level | `INFO` | logging level |

### Properties

`state` (`BotState`), `connected`, `spawned`, `username`, `host`, `port`,
`position`, `rotation`, `health`, `food`, `game_mode`.

### Methods

- `on(event, handler)` / `once` / `off` — event registration
- `wait_until_disconnected()`, `wait_until_spawned(timeout=None)`
- `disconnect()`
- `chat(msg)`, `send_command(cmd)`
- `move_to(x, y, z, timeout=30)`, `jump()`, `look_at(x, y, z)`
- `attack(target)`, `interact(target)`, `dig(block)`, `place_block(pos, item)`, `use_item()`

### Subsystems

`bot.world` (`get_block`, `is_loaded`, `get_entities`, `get_players`,
`dimension`, `day_time`), `bot.inventory` (`get_items`, `find_item`,
`equip`, `select_hotbar_slot`), `bot.navigator` (`goto`, `follow`),
`bot.movement` (`jump`, `look_at`, `set_sneak`, `set_sprint`),
`bot.player`, `bot.behaviors`, `bot.plugins`.

## `BotManager`

`add(bot)`, `remove(bot)`, `bots`, `connected`,
`wait_until_all_disconnected()`, `disconnect_all()`.

## Events

See [events.md](events.md) for the full table.
