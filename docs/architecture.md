# Architecture

```
Python application
      |
      v
Public Leafish API            (leafish/core/bot.py)
      |
      +--> EventDispatcher      (bounded asyncio queue, async handlers)
      +--> Subsystems           (world, inventory, navigator, ...)
      |
      v
leafish._native  (pybind11)   (native/src/bindings.cpp)
      |
      v
leafish::LeafishClient        (native/src/leafish_client.cpp)
      |  - packet -> event queue (Handle() overrides)
      |  - SyncAction wrappers around Botcraft behaviour tasks
      v
Botcraft::SimpleBehaviourClient
      |
      v
protocolCraft / Minecraft server
```

## Threading model

- Botcraft networking runs on its own C++ threads.
- Packet handlers only *enqueue* events (mutex + bounded deque) — they
  never touch Python.
- An asyncio pump task drains the queue every ~5 ms and dispatches to
  handlers on the event loop.
- Blocking actions (dig/goto/...) run `SyncAction` on a worker thread,
  serialized by a per-bot lock. Never call them on the event loop —
  always through `bot.*` helpers.
- Persistent movement inputs are reset by Botcraft's physics thread
  every tick (50 ms); `bot.movement` re-asserts them automatically.

## Ownership

`leafish._native.NativeClient` is owned by the Python `Leafish` object.
Its destructor disconnects and joins Botcraft threads. Python never
holds raw pointers into Botcraft.
