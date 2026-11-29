# Connection

## Lifecycle states

`CREATED -> CONNECTING -> CONNECTED -> SPAWNED -> DISCONNECTING -> DISCONNECTED`
plus `FAILED` on errors.

- `bot.connected` — login completed, play state active.
- `bot.spawned` — first position packet received (in-world).
- `wait_until_disconnected()` resolves on any disconnect.

## Auth modes

- `auth="offline"` (default): username only; for offline-mode servers
  (e.g. LAN, most test servers).
- `auth="microsoft"`: interactive Microsoft device-code flow handled by
  Botcraft; `microsoft_cache_key` caches tokens between runs.
- `auth="token"`: supply a `minecraft_token` directly.

## Timeouts and errors

`connect_timeout` bounds the login handshake; expiry raises
`LeafishTimeoutError`. Connection failures raise
`LeafishConnectionError`. Credentials are never logged.

## Reconnection

Automatic reconnection is not implemented in v1; create a new bot or
call `create_bot` again after handling `disconnect`.
