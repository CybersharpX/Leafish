"""World inspection example."""

import asyncio

from leafish import Leafish


async def main() -> None:
    bot = await Leafish.create_bot(host="localhost", port=25565, username="Surveyor")

    @bot.on("spawn")
    async def on_spawn():
        x, y, z = (int(v) for v in bot.position)
        block = await bot.world.get_block(x, y - 1, z)
        print("Block below:", block)
        print("Dimension:", bot.world.dimension)
        entities = await bot.world.get_entities()
        print(f"{len(entities)} entities loaded")
        for e in entities[:10]:
            print(" ", e)

    await bot.wait_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())
