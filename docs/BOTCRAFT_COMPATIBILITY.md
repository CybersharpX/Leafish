# Botcraft Compatibility Analysis

Analysis of [Botcraft](https://github.com/adepierre/Botcraft) at submodule
commit `3ac38b7d5e7218a7b65b025a279539f2277522d5` (protocol "latest" = 26.2 /
protocol 776 by default; other versions selectable via `BOTCRAFT_GAME_VERSION`).

## Repository architecture

- `protocolCraft/` — Minecraft protocol implementation (packet (de)serialization,
  types, handler dispatch). Header-mostly library.
- `botcraft/` — the engine: `Game/` (clients, managers, entities, world,
  inventory, physics), `AI/` (behaviour trees + reusable tasks),
  `Network/` (async networking), `Renderer/` (OpenGL, optional), `Utilities/`.
- `Examples/` — C++ example bots (HelloWorld, AFK, chat commands, mob hitter...).
- Build: CMake ≥3.19, C++20. Options for GUI, tests, docs, static/shared.
- License: **GPL-3.0**. Leafish links against Botcraft, so Leafish is
  distributed under GPL-3.0-or-later (see `LICENSE`).

## Client class hierarchy

```
ProtocolCraft::Handler
└── Botcraft::ConnectionClient        (Connect/Disconnect, chat send, auth)
    └── Botcraft::ManagersClient      (World, EntityManager, InventoryManager,
    │                                 PhysicsManager, tab list, difficulty)
        └── Botcraft::BehaviourClient (blackboard + Yield)
            └── TemplatedBehaviourClient<T> (behaviour thread, SyncAction)
                └── SimpleBehaviourClient
                    └── leafish::LeafishClient   (native/include/leafish_client.hpp)
```

`LeafishClient` adds:
- a bounded, mutex-protected event queue fed by `Handle()` overrides for
  ~20 clientbound packets;
- synchronous wrappers around `SyncAction` for Botcraft behaviour tasks.

## Feature compatibility matrix

| Capability | Botcraft support | Leafish implementation |
|---|---|---|
| Connect (offline / Microsoft / token) | `ConnectionClient::Connect*` | `Leafish.create_bot(auth=...)` |
| Connection state | `NetworkManager::GetConnectionState` | `bot.state`, `bot.connected` |
| Spawn detection | first `ClientboundPlayerPositionPacket` | `spawn` event |
| Chat send | `SendChatMessage`/`Say` task | `bot.chat()` |
| Chat receive | `ClientboundPlayerChatPacket`, `SystemChat`, `DisguisedChat` | `chat`/`system_chat`/`disguised_chat` events |
| Player join/leave | tab list diff (`player_names` map) | `player_join`/`player_leave` |
| Health/death/respawn | `ClientboundSetHealthPacket`, `RespawnPacket` | `health_change`, `death`, `respawn` |
| Position | `ClientboundPlayerPositionPacket` | `position_change`, `bot.position` |
| World/block lookup | `World::GetBlock/IsLoaded/Raycast/GetColliders` | `bot.world.get_block/is_loaded` |
| Chunks | `World` chunk map | `chunk_loaded`, `blocks_update` events |
| Entities | `EntityManager` + ~300 entity classes | `entity_spawn/despawn`, `world.get_entities` |
| Entity attack | `ServerboundAttackPacket` (≥26.1) / `InteractPacket` action=1 | `bot.attack()` |
| Entity interact | `InteractEntity` task | `bot.interact()` |
| Block interact | `InteractWithBlock` task | `interact_block` native call |
| Digging | `Dig` task (with pathfinding) | `bot.dig()` |
| Block placing | `PlaceBlock` task | `bot.place_block()` |
| Pathfinding | `GoTo`/`GoToDouble` tasks | `bot.navigator.goto()` |
| Look at | `LookAt` task, `LocalPlayer::LookAt` | `bot.look_at()` |
| Inventory read | `InventoryManager`, `Window::GetSlots` | `bot.inventory.get_items()` |
| Equip/select hotbar | `SetItemInHand`, `SelectHotbarSlot` tasks | `bot.inventory.equip()` |
| Inventory events | `ContainerSetContent/SetSlot` packets | `inventory_update`, `container_open/close` |
| Movement inputs | `LocalPlayer::SetInputs*` (reset each tick) | `bot.movement` sneak/sprint/jump |
| Flying | `StartFlying`/`StopFlying` tasks | not yet exposed |
| Eating/crafting/trading | `Eat`, `Craft*`, `Trade*` tasks | not yet exposed |
| Behaviour trees | full `Builder`/`BehaviourTree` API | not exposed in v1 |
| GUI renderer | `USE_GUI` OpenGL renderer | intentionally disabled |
| Multi-bot shared world | `World(is_shared)` + `SetSharedWorld` | not used (per-bot worlds) |

## Known limitations

- `ClientboundSectionBlocksUpdatePacket` per-block positions are packed;
  Leafish emits an aggregate `blocks_update` event rather than decoding
  every position.
- `disguised_chat` events carry no sender name (the packet does not
  expose one reliably).
- `use_item` (eat/throw) is not yet wired to a native call.
- Persistent sneak/sprint must be re-asserted every tick; Leafish does
  this internally via `bot.movement.set_sneak/set_sprint`.
- Only one blocking native action may run per bot at a time; Leafish
  serializes them with a lock.
- Microsoft auth requires an interactive/browser flow inside the
  Botcraft `ConnectMicrosoft` call and is exercised in a worker thread.
