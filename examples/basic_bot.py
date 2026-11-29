"""Basic Leafish bot: connect, greet on spawn, respond to chat, stay alive."""

import asyncio

from leafish import Leafish


async def main() -> None:
    bot = await Leafish.create_bot(
        host="localhost",
        port=25565,
        username="Leafish",
    )

    @bot.on("spawn")
    async def on_spawn():
        print("Leafish joined the world!")
        await bot.chat("Hello Minecraft!")

    @bot.on("chat")
    async def on_chat(username, message):
        print(f"<{username}> {message}")
        if message.lower() == "hi leafish":
            await bot.chat(f"Hello, {username}!")

    @bot.on("disconnect")
    async def on_disconnect(reason):
        print(f"Disconnected: {reason}")

    try:
        await bot.wait_until_disconnected()
    finally:
        await bot.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
