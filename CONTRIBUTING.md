# Contributing to Leafish

Thanks for your interest! Leafish is a serious, long-term project —
please read this before opening a PR.

## Ground rules

- **No fake functionality.** Every public API must do what it says or
  raise a clear error. Check `docs/BOTCRAFT_COMPATIBILITY.md` before
  assuming a Botcraft capability exists.
- **Don't modify `external/Botcraft`.** It's a pinned submodule.
  Propose upstream changes to Botcraft instead.
- Public API stability matters: the `Leafish.create_bot` quick-start
  contract is sacred.
- Never commit credentials or tokens.

## Development setup

```bash
git clone --recurse-submodules <repo-url>
cd Leafish
git submodule update --init --recursive
pip install -e ".[dev]"
```

Native rebuilds happen automatically on `pip install -e .` when CMake
is available. To rebuild manually:

```bash
cmake -S . -B build -DBOTCRAFT_GAME_VERSION=1.21.11
cmake --build build --config Release
```

## Testing

```bash
pytest                 # unit tests (fake native client, no server needed)
ruff check leafish tests
mypy leafish
```

Integration tests against a real server live under `tests/integration/`
and are skipped unless `LEAFISH_TEST_SERVER` is set.

## Updating Botcraft

```bash
scripts/update_botcraft.sh            # dry-run: fetch + report
scripts/update_botcraft.sh --apply    # checkout, commit, rebuild check
```

Engine updates are never auto-merged; CI validates them.
