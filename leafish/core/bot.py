"""Core bot implementation."""

from __future__ import annotations

import asyncio
import logging
import threading
from functools import partial
from typing import TYPE_CHECKING, Any

from leafish.core.config import BotConfig
from leafish.core.exceptions import (
    ActionFailedError,
    ConfigurationError,
    NotConnectedError,
)
from leafish.core.exceptions import (
    ConnectionError as LeafishConnectionError,
)
from leafish.core.exceptions import (
    TimeoutError as LeafishTimeoutError,
)
from leafish.core.lifecycle import BotState
from leafish.events.dispatcher import EventDispatcher
from leafish.native.bridge import NativeUnavailableError, create_native_client
from leafish.utils.logging import get_logger
from leafish.utils.validation import validate_username

if TYPE_CHECKING:
    from leafish.actions.interaction import InteractionController
    from leafish.actions.movement import MovementController
    from leafish.behaviors.manager import BehaviorManager
    from leafish.entities.player import LocalPlayer
    from leafish.inventory.inventory import Inventory
    from leafish.navigation.navigator import Navigator
    from leafish.plugins.manager import PluginManager
    from leafish.world.world import World

log = get_logger(__name__)

_EVENT_PUMP_INTERVAL = 0.005  # seconds between native event drains


class Leafish:
    """A Minecraft bot.

    Create instances with :meth:`create_bot`; do not instantiate
    directly.
    """

    def __init__(self, config: BotConfig) -> None:
        self.config = config
        self._state = BotState.CREATED
        self._client: Any | None = None
        self._dispatcher = EventDispatcher(bot=self)
        self._disconnect_event = asyncio.Event()
        self._spawn_event = asyncio.Event()
        self._pump_task: asyncio.Task | None = None
        self._action_lock = asyncio.Lock()
        self._native_action_lock = threading.Lock()
        self._closed = False

        # Lazy subsystems
        self._world: World | None = None
        self._inventory: Inventory | None = None
        self._navigator: Navigator | None = None
        self._movement: MovementController | None = None
        self._interaction: InteractionController | None = None
        self._player: LocalPlayer | None = None
        self._behaviors: BehaviorManager | None = None
        self._plugins: PluginManager | None = None

    # ------------------------------------------------------------------
    # Factory
    # ------------------------------------------------------------------

    @classmethod
    async def create_bot(
        cls,
        host: str = "localhost",
        port: int = 25565,
        username: str | None = None,
        *,
        auth: str = "offline",
        minecraft_token: str | None = None,
        microsoft_cache_key: str = "",
        connect_timeout: float = 30.0,
        log_level: int | str | None = None,
        **kwargs: Any,
    ) -> Leafish:
        """Create and connect a bot.

        Returns once the login sequence has completed (connection state
        ``CONNECTED``). The ``spawn`` event fires when the bot enters
        the world.

        :param host: Server hostname or IP.
        :param port: Server port (default 25565).
        :param username: Offline-mode username. Use ``auth="microsoft"``
            or ``auth="token"`` for online-mode servers.
        :param auth: ``"offline"`` (default), ``"microsoft"`` or ``"token"``.
        :param minecraft_token: Minecraft access token (auth="token").
        :param microsoft_cache_key: Cache key for Microsoft auth tokens.
        :param connect_timeout: Seconds to wait for the connection.
        :param log_level: Optional logging level override.
        """
        if username is not None:
            validate_username(username)
        config = BotConfig(
            host=host,
            port=port,
            username=username,
            auth=auth,  # type: ignore[arg-type]
            minecraft_token=minecraft_token,
            microsoft_cache_key=microsoft_cache_key,
            connect_timeout=connect_timeout,
            log_level=log_level if log_level is not None else logging.INFO,
            extra=dict(kwargs),
        )
        config.validate()

        bot = cls(config)
        try:
            await bot._connect()
        except Exception:
            await bot._safe_cleanup()
            raise
        return bot

    # ------------------------------------------------------------------
    # Connection lifecycle
    # ------------------------------------------------------------------

    async def _connect(self) -> None:
        self._set_state(BotState.CONNECTING)
        try:
            client = create_native_client()
            assert client is not None
            self._client = client
        except NativeUnavailableError as exc:
            self._set_state(BotState.FAILED)
            raise LeafishConnectionError(str(exc)) from exc

        cfg = self.config
        address = f"{cfg.host}:{cfg.port}"

        client = self._client
        assert client is not None
        if cfg.auth == "offline":
            connect_fn = partial(client.connect, address, cfg.username or "")
        elif cfg.auth == "microsoft":
            connect_fn = partial(
                client.connect_microsoft, address, cfg.microsoft_cache_key
            )
        elif cfg.auth == "token":
            connect_fn = partial(
                client.connect_token, address, cfg.minecraft_token or ""
            )
        else:
            self._set_state(BotState.FAILED)
            raise ConfigurationError(f"unknown auth mode: {cfg.auth!r}")

        log.info(
            "Connecting to %s as %s (auth=%s)",
            address,
            cfg.username or "<microsoft>",
            cfg.auth,
        )
        try:
            await asyncio.wait_for(
                asyncio.to_thread(connect_fn), timeout=cfg.connect_timeout
            )
        except asyncio.TimeoutError:
            self._set_state(BotState.FAILED)
            raise LeafishTimeoutError(
                f"connection to {address} timed out after {cfg.connect_timeout}s"
            ) from None
        except Exception as exc:
            self._set_state(BotState.FAILED)
            raise LeafishConnectionError(
                f"failed to connect to {address}: {exc}"
            ) from exc

        self._set_state(BotState.CONNECTED)
        self._pump_task = asyncio.get_running_loop().create_task(self._event_pump())
        log.info("Connected to %s", address)

    async def disconnect(self) -> None:
        """Disconnect gracefully and release native resources."""
        if self._state in (
            BotState.DISCONNECTING,
            BotState.DISCONNECTED,
            BotState.FAILED,
        ):
            return
        self._set_state(BotState.DISCONNECTING)
        client = self._client
        if client is not None:
            try:
                await asyncio.to_thread(client.disconnect)
            except Exception:
                log.exception("Error during native disconnect")
        await self._finalize_disconnect("client disconnect")

    async def wait_until_disconnected(self) -> None:
        """Block until the bot disconnects (server-side or via disconnect())."""
        await self._disconnect_event.wait()

    async def wait_until_spawned(self, timeout: float | None = None) -> None:
        """Block until the bot has spawned into the world."""
        if timeout is None:
            await self._spawn_event.wait()
        else:
            await asyncio.wait_for(self._spawn_event.wait(), timeout)

    async def _finalize_disconnect(self, reason: str) -> None:
        if self._closed:
            return
        self._closed = True
        if self._state != BotState.FAILED:
            self._set_state(BotState.DISCONNECTED)
        self._disconnect_event.set()

        pump = self._pump_task
        self._pump_task = None
        current = asyncio.current_task()
        if pump is not None and pump is not current and not pump.done():
            pump.cancel()
            try:
                await pump
            except (asyncio.CancelledError, Exception):
                pass

        try:
            if self._behaviors is not None:
                await self._behaviors.stop_all()
        finally:
            await self._dispatcher.aclose()
        log.info("Disconnected: %s", reason)

    async def _safe_cleanup(self) -> None:
        try:
            await self.disconnect()
        except Exception:
            pass

    def _set_state(self, state: BotState) -> None:
        old = self._state
        self._state = state
        if old != state:
            log.debug("state: %s -> %s", old.value, state.value)

    # ------------------------------------------------------------------
    # Event pump
    # ------------------------------------------------------------------

    async def _event_pump(self) -> None:
        client = self._client
        assert client is not None
        try:
            while self._state not in (BotState.DISCONNECTED, BotState.FAILED):
                events = client.pop_events(256)
                for name, args in events:
                    await self._handle_native_event(name, args)
                if not events:
                    await asyncio.sleep(_EVENT_PUMP_INTERVAL)
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("Event pump failed")
        finally:
            await self._finalize_disconnect("connection closed")

    async def _handle_native_event(self, name: str, args: list) -> None:
        if name == "spawn":
            self._set_state(BotState.SPAWNED)
            self._spawn_event.set()
        elif name == "disconnect":
            self._set_state(BotState.DISCONNECTED)
            self._disconnect_event.set()
            # Dispatch so handlers observe the reason, then let the pump
            # loop exit and finalize cleanup.
            self._dispatcher.dispatch("disconnect", *args)
            return
        elif name == "connect":
            pass  # state already CONNECTED
        self._dispatcher.dispatch(name, *args)

    # ------------------------------------------------------------------
    # Public event API
    # ------------------------------------------------------------------

    def on(self, event_name: str, handler: Any = None):
        """Register an event handler. See :class:`EventDispatcher`."""
        return self._dispatcher.on(event_name, handler)

    def once(self, event_name: str, handler: Any):
        return self._dispatcher.once(event_name, handler)

    def off(self, event_name: str, handler: Any) -> bool:
        return self._dispatcher.off(event_name, handler)

    # ------------------------------------------------------------------
    # Native call helpers
    # ------------------------------------------------------------------

    def _require_client(self) -> Any:
        if self._client is None or self._state in (
            BotState.DISCONNECTED,
            BotState.FAILED,
            BotState.DISCONNECTING,
            BotState.CREATED,
        ):
            raise NotConnectedError(f"bot is not connected (state={self._state.value})")
        return self._client

    async def _call_native(self, fn: Any, *args: Any) -> Any:
        """Run a (potentially blocking) native getter off the event loop."""
        self._require_client()
        return await asyncio.to_thread(fn, *args)

    async def _call_native_threadsafe(self, fn: Any, *args: Any) -> Any:
        return await asyncio.to_thread(fn, *args)

    async def _run_action(
        self,
        fn: Any,
        *args: Any,
        action: str = "action",
        timeout: float | None = None,
        native_timeout_ms: int | None = None,
    ) -> bool:
        """Run a blocking native action serialized per-bot.

        Returns the native boolean result; raises on failure/timeout.
        """
        self._require_client()

        def _worker() -> bool:
            # Serialize native SyncAction calls: Botcraft's behaviour
            # stepping is not safe for concurrent callers.
            with self._native_action_lock:
                return bool(fn(*args))

        async with self._action_lock:
            try:
                if timeout is not None:
                    result = await asyncio.wait_for(
                        asyncio.to_thread(_worker), timeout=timeout
                    )
                else:
                    result = await asyncio.to_thread(_worker)
            except asyncio.TimeoutError:
                raise LeafishTimeoutError(
                    f"{action} timed out after {timeout}s"
                ) from None
            except NotConnectedError:
                raise
            except Exception as exc:
                raise ActionFailedError(f"{action} failed: {exc}") from exc

        if not result:
            raise ActionFailedError(f"{action} did not complete successfully")
        return True

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def state(self) -> BotState:
        return self._state

    @property
    def connected(self) -> bool:
        return self._state in (BotState.CONNECTED, BotState.SPAWNED)

    @property
    def spawned(self) -> bool:
        return self._state == BotState.SPAWNED

    @property
    def username(self) -> str | None:
        if self._client is not None:
            name = self._client.get_username()
            if name:
                return name
        return self.config.username

    @property
    def host(self) -> str:
        return self.config.host

    @property
    def port(self) -> int:
        return self.config.port

    @property
    def position(self) -> tuple[float, float, float]:
        pos = self._client.get_position() if self._client else []
        return (pos[0], pos[1], pos[2]) if pos else (0.0, 0.0, 0.0)

    @property
    def rotation(self) -> tuple[float, float]:
        rot = self._client.get_rotation() if self._client else []
        return (rot[0], rot[1]) if rot else (0.0, 0.0)

    @property
    def health(self) -> float:
        return self._client.get_health() if self._client else 0.0

    @property
    def food(self) -> int:
        return self._client.get_food() if self._client else 0

    @property
    def game_mode(self) -> str:
        return self._client.get_game_mode() if self._client else "unknown"

    # ------------------------------------------------------------------
    # Subsystems (lazy)
    # ------------------------------------------------------------------

    @property
    def world(self) -> World:
        if self._world is None:
            from leafish.world.world import World

            self._world = World(self)
        return self._world

    @property
    def inventory(self) -> Inventory:
        if self._inventory is None:
            from leafish.inventory.inventory import Inventory

            self._inventory = Inventory(self)
        return self._inventory

    @property
    def navigator(self) -> Navigator:
        if self._navigator is None:
            from leafish.navigation.navigator import Navigator

            self._navigator = Navigator(self)
        return self._navigator

    @property
    def player(self) -> LocalPlayer:
        if self._player is None:
            from leafish.entities.player import LocalPlayer

            self._player = LocalPlayer(self)
        return self._player

    @property
    def movement(self) -> MovementController:
        if self._movement is None:
            from leafish.actions.movement import MovementController

            self._movement = MovementController(self)
        return self._movement

    @property
    def actions(self) -> InteractionController:
        if self._interaction is None:
            from leafish.actions.interaction import InteractionController

            self._interaction = InteractionController(self)
        return self._interaction

    @property
    def behaviors(self) -> BehaviorManager:
        if self._behaviors is None:
            from leafish.behaviors.manager import BehaviorManager

            self._behaviors = BehaviorManager(self)
        return self._behaviors

    @property
    def plugins(self) -> PluginManager:
        if self._plugins is None:
            from leafish.plugins.manager import PluginManager

            self._plugins = PluginManager(self)
        return self._plugins

    # ------------------------------------------------------------------
    # Convenience API (spec examples)
    # ------------------------------------------------------------------

    async def chat(self, message: str) -> bool:
        return await self.actions.chat(message)

    async def send_command(self, command: str) -> bool:
        return await self.actions.send_command(command)

    async def move_to(
        self, x: float, y: float, z: float, *, timeout: float = 30.0
    ) -> bool:
        return await self.navigator.goto(x, y, z, timeout=timeout)

    async def jump(self) -> None:
        await self.movement.jump()

    async def look_at(self, x: float, y: float, z: float) -> bool:
        return await self.movement.look_at(x, y, z)

    async def attack(self, target: Any) -> bool:
        return await self.actions.attack(target)

    async def interact(self, target: Any) -> bool:
        return await self.actions.interact(target)

    async def dig(self, block: Any) -> bool:
        return await self.actions.dig(block)

    async def place_block(self, position: Any, block: Any) -> bool:
        # Accept both (position, item_name) orderings gracefully.
        if isinstance(block, str):
            return await self.actions.place_block(block, position)
        return await self.actions.place_block(str(position), block)

    async def use_item(self) -> bool:
        return await self.actions.use_item()

    async def __aenter__(self) -> Leafish:
        return self

    async def __aexit__(self, *exc: Any) -> None:
        await self.disconnect()

    def __repr__(self) -> str:
        return f"Leafish({self.username or '?'} @ {self.host}:{self.port}, {self._state.value})"
