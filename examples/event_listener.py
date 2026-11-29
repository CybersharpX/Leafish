"""Event listener example: log every event the bot receives."""

import asyncio

from leafish import Leafish


async def main() -> None:
    bot = await Leafish.create_bot(host="localhost", port=25565, username="Listener")

    @bot.on("*")
    async def on_anything(name, *args):
        print(f"[{name}] {args}")

    await bot.wait_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())
