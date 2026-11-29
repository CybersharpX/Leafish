"""Entity tracking example."""

import asyncio

from leafish import Leafish


async def main() -> None:
    bot = await Leafish.create_bot(host="localhost", port=25565, username="Spotter")

    @bot.on("entity_spawn")
    async def on_spawn(entity_id, entity_type):
        print(f"entity spawned: id={entity_id} type={entity_type}")

    @bot.on("entity_despawn")
    async def on_despawn(entity_id):
        print(f"entity despawned: id={entity_id}")

    await bot.wait_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())
