# Events

Register handlers with `@bot.on("name")`. Handlers may be `async def` or
plain functions; arguments are passed positionally. Handlers taking
fewer parameters than the event provides are called with a prefix of
the arguments; a handler annotated with a single `Event` parameter
receives the full event object.

| Event | Arguments | Description |
|---|---|---|
| `connect` | — | login sequence completed |
| `disconnect` | `reason` | connection closed |
| `spawn` | `x, y, z` | bot entered the world |
| `respawn` | — | player respawned |
| `chat` | `username, message` | player chat message |
| `system_chat` | `message` | system/overlay chat |
| `disguised_chat` | `message` | disguised chat (no sender) |
| `player_join` | `username` | tab-list join |
| `player_leave` | `username` | tab-list leave |
| `health_change` | `health, food` | health/food update |
| `death` | `health` | health reached 0 |
| `position_change` | `x, y, z, yaw, pitch` | server position update |
| `block_update` | `x, y, z, blockstate_id` | single block change |
| `blocks_update` | `chunk_x, chunk_z, count` | multi-block section update |
| `chunk_loaded` | `chunk_x, chunk_z` | chunk received |
| `entity_spawn` | `entity_id, entity_type` | entity added |
| `entity_despawn` | `entity_id` | entity removed |
| `inventory_update` | `container_id, slot_or_count` | container content changed |
| `container_open` / `container_close` | — | container UI opened/closed |
| `error` | `message` | internal error (reserved) |
| `*` | `name, *args` | wildcard: every event |

Exceptions inside handlers are logged and never crash the bot.
The dispatch queue is bounded; slow handlers cause drops (logged).
