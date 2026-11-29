"""Custom plugin example."""

import asyncio

from leafish import Leafish
from leafish.plugins import Plugin


class AfkPlugin(Plugin):
    name = "afk"
    version = "1.0.0"

    async def on_load(self):
        print(f"AFK plugin loaded on {self.bot.username}")

    async def on_chat(self, username, message):
        if message == "!afk":
            await self.bot.chat("Going AFK")


async def main() -> None:
    bot = await Leafish.create_bot(host="localhost", port=25565, username="PluginBot")
    await bot.plugins.load(AfkPlugin)
    await bot.wait_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())
