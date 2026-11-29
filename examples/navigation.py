"""Navigation example: pathfind to coordinates with a timeout."""

import asyncio

from leafish import Leafish, NavigationError


async def main() -> None:
    bot = await Leafish.create_bot(host="localhost", port=25565, username="Navigator")

    @bot.on("spawn")
    async def on_spawn():
        try:
            await bot.navigator.goto(100, 64, 100, tolerance=2, timeout=30)
            print("Navigation complete")
        except NavigationError as exc:
            print(f"Navigation failed: {exc}")

    await bot.wait_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())
