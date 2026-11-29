"""Inventory example: list items and equip a sword."""

import asyncio

from leafish import Leafish


async def main() -> None:
    bot = await Leafish.create_bot(host="localhost", port=25565, username="Looter")

    @bot.on("spawn")
    async def on_spawn():
        await asyncio.sleep(2)  # let inventory sync
        for item in await bot.inventory.get_items():
            print(item)
        if await bot.inventory.find_item("sword"):
            await bot.inventory.equip("sword")
            print("Sword equipped")

    await bot.wait_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())
