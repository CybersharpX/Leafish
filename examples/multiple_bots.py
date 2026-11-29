"""Multiple bots example using BotManager."""

import asyncio

from leafish import BotManager, Leafish


async def main() -> None:
    manager = BotManager()

    bot1 = await Leafish.create_bot(host="localhost", port=25565, username="BotOne")
    bot2 = await Leafish.create_bot(host="localhost", port=25565, username="BotTwo")

    manager.add(bot1)
    manager.add(bot2)

    @bot1.on("chat")
    async def on_chat(username, message):
        if username == "BotTwo":
            await bot1.chat("I see you, BotTwo!")

    await manager.wait_until_all_disconnected()


if __name__ == "__main__":
    asyncio.run(main())
