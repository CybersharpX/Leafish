"""Async event dispatcher.

Handlers may be coroutines or plain callables. Dispatch is serialized
through a bounded queue so a slow handler cannot block the networking
thread or grow memory without limit. A failing handler never crashes
the bot; exceptions are logged.
"""

from __future__ import annotations

import asyncio
import inspect
import logging
from collections import defaultdict
from collections.abc import Callable
from typing import Any

from leafish.events.event import Event

log = logging.getLogger("leafish.events")

Handler = Callable[..., Any]
MAX_PENDING_EVENTS = 2048


class EventDispatcher:
    """Per-bot event registry and async dispatch queue."""

    def __init__(
        self, bot: Any | None = None, max_pending: int = MAX_PENDING_EVENTS
    ) -> None:
        self._bot = bot
        self._handlers: dict[str, list[Handler]] = defaultdict(list)
        self._queue: asyncio.Queue[Event] = asyncio.Queue(maxsize=max_pending)
        self._task: asyncio.Task | None = None
        self._closed = False
        self._dropped = 0

    # -- registration -------------------------------------------------

    def on(self, event_name: str, handler: Handler | None = None) -> Callable:
        """Register *handler* for *event_name*.

        Usable as ``@bot.on("chat")`` or ``bot.on("chat", fn)``.
        """

        def decorator(fn: Handler) -> Handler:
            self._handlers[event_name].append(fn)
            return fn

        if handler is not None:
            return decorator(handler)
        return decorator

    def once(self, event_name: str, handler: Handler) -> Handler:
        """Register a handler that is removed after its first invocation."""

        @self.on(event_name)
        async def _once_wrapper(*args: Any, **kwargs: Any) -> Any:
            try:
                return await self._invoke(handler, args, kwargs)
            finally:
                self.off(event_name, _once_wrapper)

        return _once_wrapper

    def off(self, event_name: str, handler: Handler) -> bool:
        """Remove *handler* from *event_name*. Returns True if removed."""
        handlers = self._handlers.get(event_name)
        if not handlers:
            return False
        try:
            handlers.remove(handler)
            return True
        except ValueError:
            return False

    def remove_all(self, event_name: str | None = None) -> None:
        if event_name is None:
            self._handlers.clear()
        else:
            self._handlers.pop(event_name, None)

    # -- dispatch -----------------------------------------------------

    def dispatch(self, name: str, *args: Any) -> None:
        """Enqueue an event for asynchronous delivery.

        Safe to call from any thread via ``loop.call_soon_threadsafe``;
        this method itself must run on the event loop.
        """
        if self._closed:
            return
        event = Event(name=name, args=tuple(args), bot=self._bot)
        try:
            self._queue.put_nowait(event)
        except asyncio.QueueFull:
            self._dropped += 1
            if self._dropped == 1 or self._dropped % 100 == 0:
                log.warning(
                    "Event queue full (%s); dropped %d event(s). "
                    "A handler is too slow.",
                    name,
                    self._dropped,
                )
        self._ensure_runner()

    def _ensure_runner(self) -> None:
        if self._task is None or self._task.done():
            self._task = asyncio.get_running_loop().create_task(self._run())

    async def _run(self) -> None:
        while True:
            event = await self._queue.get()
            handlers = list(self._handlers.get(event.name, ()))
            wildcard = list(self._handlers.get("*", ()))
            for handler in handlers:
                try:
                    await self._invoke(handler, event.args, {})
                except asyncio.CancelledError:
                    raise
                except Exception:
                    log.exception(
                        "Event handler %r failed for event %r", handler, event.name
                    )
            for handler in wildcard:
                try:
                    await self._invoke(handler, (event.name, *event.args), {})
                except asyncio.CancelledError:
                    raise
                except Exception:
                    log.exception(
                        "Wildcard handler %r failed for event %r", handler, event.name
                    )
            self._queue.task_done()

    async def _invoke(self, handler: Handler, args: tuple, kwargs: dict) -> Any:
        # Support handlers taking a single Event, or *args matching the
        # event's positional arguments.
        try:
            sig = inspect.signature(handler)
            params = list(sig.parameters.values())
            wants_event = (
                len(params) == 1
                and params[0].kind
                in (
                    inspect.Parameter.POSITIONAL_ONLY,
                    inspect.Parameter.POSITIONAL_OR_KEYWORD,
                )
                and params[0].annotation in (Event, "Event")
            )
            positional = [
                p
                for p in params
                if p.kind
                in (
                    inspect.Parameter.POSITIONAL_ONLY,
                    inspect.Parameter.POSITIONAL_OR_KEYWORD,
                )
            ]
            has_varargs = any(
                p.kind == inspect.Parameter.VAR_POSITIONAL for p in params
            )
        except (TypeError, ValueError):
            wants_event = False
            positional = []
            has_varargs = True

        if wants_event:
            call = handler(
                Event(name="", args=args, bot=self._bot)
                if not isinstance(args, Event)
                else args
            )
        else:
            call_args = (
                args
                if has_varargs or len(positional) >= len(args)
                else args[: len(positional)]
            )
            call = handler(*call_args, **kwargs)

        if inspect.isawaitable(call):
            return await call
        return call

    async def wait_closed(self) -> None:
        """Wait until the dispatch queue has been fully processed."""
        await self._queue.join()

    async def aclose(self) -> None:
        """Stop dispatching and drain remaining events."""
        self._closed = True
        if self._task is not None:
            await self._queue.join()
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None
