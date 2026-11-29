"""Tests using a fake native client so no Minecraft server / native
build is required."""

import asyncio

import pytest

from leafish.core.bot import Leafish
from leafish.core.config import BotConfig
from leafish.core.exceptions import NotConnectedError
from leafish.core.lifecycle import BotState


class FakeNativeClient:
    """Minimal stand-in for leafish._native.NativeClient."""

    def __init__(self):
        self.events = []
        self.connected = False
        self.disconnected = False
        self.actions = []

    def connect(self, address, username):
        self.connected = True
        self.address = address
        self.username = username
        self.events.append(("connect", []))

    def connect_microsoft(self, address, cache_key=""):
        self.connect(address, "")

    def connect_token(self, address, token):
        self.connect(address, "token-user")

    def disconnect(self):
        self.disconnected = True
        self.connected = False
        self.events.append(("disconnect", ["client disconnect"]))

    def is_connected(self):
        return self.connected

    def get_username(self):
        return self.username if hasattr(self, "username") else ""

    def pop_events(self, max_events=512):
        out, self.events = self.events[:max_events], self.events[max_events:]
        return out

    def get_position(self):
        return [1.0, 2.0, 3.0]

    def get_rotation(self):
        return [0.0, 0.0]

    def get_health(self):
        return 20.0

    def get_food(self):
        return 20

    def get_game_mode(self):
        return "survival"

    def get_block_name(self, x, y, z):
        return ["minecraft:stone", "1"]

    def is_block_loaded(self, x, y, z):
        return True

    def get_entities(self):
        return []

    def get_online_players(self):
        return []

    def get_inventory_items(self):
        return []

    def get_selected_hotbar_slot(self):
        return 0

    def get_dimension(self):
        return "minecraft:overworld"

    def get_day_time(self):
        return 0

    # actions
    def _record(self, name, fn):
        def wrapper(*args):
            self.actions.append((name, args))
            return fn(*args)

        return wrapper

    def say(self, message):
        return self._record("say", lambda m: True)(message)

    def goto(
        self, x, y, z, dist_tolerance=1, timeout_ms=30000, allow_jump=True, sprint=True
    ):
        return self._record("goto", lambda *a: True)(
            x, y, z, dist_tolerance, timeout_ms, allow_jump, sprint
        )

    def dig(self, x, y, z, timeout_ms=10000):
        return self._record("dig", lambda *a: True)(x, y, z, timeout_ms)

    def equip_item(self, item_name):
        return self._record("equip_item", lambda *a: True)(item_name)

    def look_at(self, x, y, z):
        return self._record("look_at", lambda *a: True)(x, y, z)

    def set_input_jump(self, value):
        pass

    def set_input_sneak(self, value):
        pass

    def set_input_sprint(self, value):
        pass

    def respawn(self):
        pass


@pytest.fixture
def fake_native(monkeypatch):
    client = FakeNativeClient()
    monkeypatch.setattr("leafish.core.bot.create_native_client", lambda: client)
    return client


async def _make_bot(fake_native) -> Leafish:
    return await Leafish.create_bot(host="localhost", port=25565, username="TestBot")


async def test_create_bot_connects(fake_native):
    bot = await _make_bot(fake_native)
    assert bot.connected
    assert bot.state == BotState.CONNECTED
    assert bot.username == "TestBot"
    await bot.disconnect()


async def test_spawn_and_chat_events(fake_native):
    bot = await _make_bot(fake_native)
    seen = []

    @bot.on("spawn")
    async def on_spawn():
        seen.append("spawn")

    @bot.on("chat")
    async def on_chat(username, message):
        seen.append((username, message))

    fake_native.events.append(("spawn", [1.0, 64.0, 1.0]))
    fake_native.events.append(("chat", ["Steve", "hi"]))
    await asyncio.sleep(0.1)
    assert bot.spawned
    assert seen == ["spawn", ("Steve", "hi")]
    await bot.disconnect()


async def test_wait_until_disconnected(fake_native):
    bot = await _make_bot(fake_native)
    task = asyncio.ensure_future(bot.wait_until_disconnected())
    await bot.disconnect()
    await asyncio.wait_for(task, 2)
    assert bot.state == BotState.DISCONNECTED


async def test_chat_action(fake_native):
    bot = await _make_bot(fake_native)
    await bot.chat("Hello!")
    assert ("say", ("Hello!",)) in fake_native.actions
    await bot.disconnect()


async def test_navigator_goto(fake_native):
    bot = await _make_bot(fake_native)
    ok = await bot.navigator.goto(100, 64, 100, timeout=5)
    assert ok
    assert ("goto", (100, 64, 100, 1, 5000, True, True)) in fake_native.actions
    await bot.disconnect()


async def test_world_get_block(fake_native):
    bot = await _make_bot(fake_native)
    block = await bot.world.get_block(0, 64, 0)
    assert block is not None
    assert block.name == "minecraft:stone"
    assert block.position == (0, 64, 0)
    await bot.disconnect()


async def test_inventory_equip(fake_native):
    bot = await _make_bot(fake_native)
    await bot.inventory.equip("diamond_sword")
    assert ("equip_item", ("diamond_sword",)) in fake_native.actions
    await bot.disconnect()


async def test_actions_require_connection():
    cfg = BotConfig(username="x")
    bot = Leafish(cfg)
    with pytest.raises(NotConnectedError):
        await bot.chat("hi")


async def test_disconnect_event_from_server(fake_native):
    bot = await _make_bot(fake_native)
    fake_native.events.append(("disconnect", ["server closed"]))
    await asyncio.sleep(0.1)
    assert bot.state == BotState.DISCONNECTED
    assert bot._disconnect_event.is_set()
