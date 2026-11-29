"""Movement example: jump, look around, walk to a position."""

import asyncio

from leafish import Leafish


async def main() -> None:
    bot = await Leafish.create_bot(host="localhost", port=25565, username="Walker")

    @bot.on("spawn")
    async def on_spawn():
        print("Position:", bot.position)
        await bot.jump()
        await bot.look_at(bot.position[0] + 10, bot.position[1], bot.position[2] + 10)
        await bot.move_to(
            bot.position[0] + 5, bot.position[1], bot.position[2] + 5, timeout=20
        )
        print("Arrived at:", bot.position)

    await bot.wait_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())
