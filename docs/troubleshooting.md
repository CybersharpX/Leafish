# Troubleshooting

## `NativeUnavailableError` / `leafish._native` missing

The C++ extension wasn't built. Install with `pip install -e .` from a
source checkout with the submodule initialized, or use a wheel.

## `failed to connect`

- Wrong `BOTCRAFT_GAME_VERSION` for your server (protocol mismatch).
- Server requires online-mode auth → use `auth="microsoft"`/`"token"`.
- Check host/port; `connect_timeout` may be too low on slow networks.

## Bot connects but never spawns

Check server logs; ensure the account isn't banned/duplicated. The
`spawn` event fires on the first position packet.

## Navigation fails

- Chunks must be loaded; `await bot.world.is_loaded(x,y,z)` first.
- No path exists (enclosed area, unloaded chunks).
- Increase `timeout`/`tolerance`.

## Events seem delayed

Handlers run on the asyncio loop; a slow handler delays later events.
Keep handlers fast or offload work with `asyncio.create_task`.

## Build failures

- Need CMake ≥3.19, C++20 compiler, OpenSSL/zlib dev packages.
- `git submodule update --init --recursive` must succeed first.
