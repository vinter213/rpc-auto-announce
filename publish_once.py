import os
import sys
import discord
from dotenv import load_dotenv


load_dotenv()

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
ANNOUNCE_CHANNEL_ID = int(os.getenv("ANNOUNCE_CHANNEL_ID", "0"))

MESSAGE_FILE = "message.txt"
IMAGE_FILE = "image.png"


def load_message_text():
    if not os.path.exists(MESSAGE_FILE):
        return "Файл message.txt не найден."

    with open(MESSAGE_FILE, "r", encoding="utf-8") as file:
        return file.read().strip()


intents = discord.Intents.default()
client = discord.Client(intents=intents)


@client.event
async def on_ready():
    print(f"Бот запущен как: {client.user}")

    try:
        channel = client.get_channel(ANNOUNCE_CHANNEL_ID)

        if channel is None:
            channel = await client.fetch_channel(ANNOUNCE_CHANNEL_ID)

        text = load_message_text()

        if os.path.exists(IMAGE_FILE):
            message = await channel.send(
                content=text,
                file=discord.File(IMAGE_FILE)
            )
        else:
            message = await channel.send(content=text)

        try:
            await message.publish()
            print("Объявление отправлено и опубликовано.")
        except discord.Forbidden:
            print("Сообщение отправлено, но публикация не сработала.")
            print("Проверь, что канал является Announcement Channel и у бота есть Manage Messages.")
        except discord.HTTPException as error:
            print(f"Сообщение отправлено, но публикация не сработала: {error}")

    except Exception as error:
        print(f"Ошибка: {error}")

    await client.close()


if not DISCORD_TOKEN:
    print("Ошибка: DISCORD_TOKEN не найден.")
    sys.exit(1)

if ANNOUNCE_CHANNEL_ID == 0:
    print("Ошибка: ANNOUNCE_CHANNEL_ID не найден.")
    sys.exit(1)

client.run(DISCORD_TOKEN)