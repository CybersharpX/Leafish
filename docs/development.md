# Development

```bash
git clone --recurse-submodules <repo-url>
cd Leafish
pip install -e ".[dev]"
pytest
ruff check leafish tests
mypy leafish
```

## Layout

- `leafish/` — public Python API (core, events, world, entities,
  inventory, navigation, actions, behaviors, plugins, utils)
- `native/` — C++ bridge: `include/leafish_client.hpp`,
  `src/leafish_client.cpp`, `src/bindings.cpp`
- `external/Botcraft` — pinned engine submodule (do not edit)
- `tests/` — pytest suite; `test_bot_fake.py` runs without a server

## Conventions

- Public API is asyncio-first; blocking native calls always go through
  `_run_action`/`_call_native` (worker threads).
- New events: add a `Handle()` override in `leafish_client.cpp`, push
  via `PushEvent`, document in `docs/events.md`.
- New actions: prefer Botcraft `SyncAction` tasks; serialize via the
  per-bot native lock.
- Type annotations + docstrings on all public methods.
