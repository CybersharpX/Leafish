import asyncio

from leafish.events.dispatcher import EventDispatcher


async def test_async_handler_receives_args():
    d = EventDispatcher()
    got = []

    @d.on("chat")
    async def on_chat(username, message):
        got.append((username, message))

    d.dispatch("chat", "Steve", "hello")
    await d.wait_closed() if False else await asyncio.sleep(0.05)
    await d.aclose()
    assert got == [("Steve", "hello")]


async def test_sync_handler_supported():
    d = EventDispatcher()
    got = []

    def on_ping():
        got.append("pong")

    d.on("ping", on_ping)
    d.dispatch("ping")
    await asyncio.sleep(0.05)
    await d.aclose()
    assert got == ["pong"]


async def test_multiple_handlers_and_isolation():
    d = EventDispatcher()
    results = []

    @d.on("evt")
    async def bad():
        raise RuntimeError("boom")

    @d.on("evt")
    async def good():
        results.append("ok")

    d.dispatch("evt")
    await asyncio.sleep(0.05)
    await d.aclose()
    assert results == ["ok"]


async def test_off_removes_handler():
    d = EventDispatcher()
    calls = []

    async def h():
        calls.append(1)

    d.on("x", h)
    assert d.off("x", h) is True
    d.dispatch("x")
    await asyncio.sleep(0.02)
    await d.aclose()
    assert calls == []


async def test_wildcard_handler():
    d = EventDispatcher()
    seen = []

    @d.on("*")
    async def all_events(name, *args):
        seen.append(name)

    d.dispatch("a")
    d.dispatch("b")
    await asyncio.sleep(0.05)
    await d.aclose()
    assert seen == ["a", "b"]
