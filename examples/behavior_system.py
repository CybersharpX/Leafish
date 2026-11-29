"""Behavior system example."""

import asyncio

from leafish import Behavior, Leafish


class GreetingBehavior(Behavior):
    async def on_spawn(self):
        await self.bot.chat("Hello!")

    async def on_chat(self, username, message):
        if message == "!hello":
            await self.bot.chat(f"Hello, {username}!")


async def main() -> None:
    bot = await Leafish.create_bot(host="localhost", port=25565, username="Bot")
    await bot.behaviors.add(GreetingBehavior())
    await bot.wait_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())
