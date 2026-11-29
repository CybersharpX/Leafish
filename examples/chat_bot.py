"""Chat command bot example."""

import asyncio

from leafish import Leafish


async def main() -> None:
    bot = await Leafish.create_bot(host="localhost", port=25565, username="CmdBot")

    @bot.on("chat")
    async def on_chat(username, message):
        if not message.startswith("!"):
            return
        cmd = message[1:].split()[0].lower()
        if cmd == "pos":
            await bot.chat(f"My position: {bot.position}")
        elif cmd == "health":
            await bot.chat(f"Health: {bot.health}, food: {bot.food}")
        elif cmd == "time":
            await bot.chat(f"Day time: {bot.world.day_time}")

    await bot.wait_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())
