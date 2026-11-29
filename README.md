# Leafish

A powerful, production-grade Python Minecraft bot framework powered by
[Botcraft](https://github.com/adepierre/Botcraft).

Leafish provides a high-level, asyncio-first Python API on top of
Botcraft's C++ Minecraft protocol engine: connect bots, react to events,
chat, move, pathfind, inspect the world, manage inventory, and compose
behaviors and plugins — without touching C++.

> **License:** Leafish is licensed under GPL-3.0-or-later because it
> links against Botcraft (GPL-3.0). See `LICENSE`.

## Features

- `await Leafish.create_bot(...)` — one-call async bot creation
- Event-driven API: `@bot.on("chat")`, `@bot.on("spawn")`, wildcard `"*"`
- Chat, commands, movement, jumping, looking
- Pathfinding navigation (`bot.navigator.goto`)
- World/block queries, entity tracking, inventory management
- Digging, block placing, entity interaction and attacks
- Multiple independent bots via `BotManager`
- Extensible `Behavior` and `Plugin` systems
- Structured logging, explicit lifecycle states, bounded event queues

## Quick start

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

See `examples/` for more (navigation, inventory, multiple bots, plugins).

## Installation

Requires Python ≥ 3.10, CMake ≥ 3.19 and a C++20 compiler for the native
extension (Botcraft engine is compiled from the pinned submodule).

```bash
git clone --recurse-submodules <repo-url>
cd Leafish
pip install -e ".[dev]"        # development install (builds native ext)
pip install leafish            # from PyPI (prebuilt wheels when available)
```

Botcraft is pinned via Git submodule at `external/Botcraft`. Update it
with `scripts/update_botcraft.sh` (validates the new revision builds
before committing).

## Project layout

```
leafish/          Python package (public API + wrappers)
native/           pybind11 C++ bridge (leafish._native)
external/Botcraft Pinned Botcraft engine (Git submodule)
tests/            pytest suite (runs without a server via fakes)
examples/         Runnable example bots
docs/             Documentation
tests + CI        .github/workflows
```

## Documentation

See `docs/` — start with `docs/quickstart.md`, `docs/api-reference.md`,
and `docs/BOTCRAFT_COMPATIBILITY.md` for the engine capability matrix.

## Development

```bash
pip install -e ".[dev]"
pytest
ruff check leafish tests
mypy leafish
```

Releases: GitHub Releases every 14 days, PyPI monthly (see
`docs/releases.md`).
