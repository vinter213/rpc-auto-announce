import os
import json
import asyncio
from datetime import datetime
from zoneinfo import ZoneInfo

import discord
from discord.ext import commands, tasks
from dotenv import load_dotenv


load_dotenv()

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
ANNOUNCE_CHANNEL_ID = int(os.getenv("ANNOUNCE_CHANNEL_ID", "0"))
OWNER_ID = int(os.getenv("OWNER_ID", "0"))

TIMEZONE = ZoneInfo("Asia/Almaty")

# 0 = понедельник, 1 = вторник, 2 = среда, 3 = четверг,
# 4 = пятница, 5 = суббота, 6 = воскресенье
WEEKDAY = 0
HOUR = 18
MINUTE = 0

STATE_FILE = "state.json"
MESSAGE_FILE = "message.txt"
IMAGE_FILE = "image.png"

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)


def load_state():
    if not os.path.exists(STATE_FILE):
        return {"last_publish_key": ""}

    try:
        with open(STATE_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    except Exception:
        return {"last_publish_key": ""}


def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as file:
        json.dump(state, file, ensure_ascii=False, indent=4)


def load_message_text():
    if not os.path.exists(MESSAGE_FILE):
        return "Текст объявления не найден. Создай файл message.txt рядом с bot.py"

    with open(MESSAGE_FILE, "r", encoding="utf-8") as file:
        return file.read().strip()


async def publish_announcement():
    channel = bot.get_channel(ANNOUNCE_CHANNEL_ID)

    if channel is None:
        channel = await bot.fetch_channel(ANNOUNCE_CHANNEL_ID)

    if channel is None:
        raise RuntimeError("Канал не найден. Проверь ANNOUNCE_CHANNEL_ID в .env")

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
        return True, "Объявление отправлено и опубликовано."
    except discord.Forbidden:
        return False, (
            "Сообщение отправлено, но не опубликовано. "
            "Проверь, что канал является Announcement Channel и у бота есть Manage Messages."
        )
    except discord.HTTPException as error:
        return False, f"Сообщение отправлено, но публикация не сработала: {error}"


def is_owner(ctx):
    return ctx.author.id == OWNER_ID


@bot.event
async def on_ready():
    print("--------------------------------")
    print(f"Бот запущен как: {bot.user}")
    print(f"ID канала объявлений: {ANNOUNCE_CHANNEL_ID}")
    print("Расписание: каждый понедельник в 18:00 по Алматы")
    print("--------------------------------")

    if not weekly_checker.is_running():
        weekly_checker.start()


@tasks.loop(minutes=1)
async def weekly_checker():
    now = datetime.now(TIMEZONE)

    if now.weekday() != WEEKDAY:
        return

    if now.hour != HOUR or now.minute != MINUTE:
        return

    publish_key = now.strftime("%Y-%m-%d-%H-%M")
    state = load_state()

    if state.get("last_publish_key") == publish_key:
        return

    success, result = await publish_announcement()
    print(result)

    if success:
        state["last_publish_key"] = publish_key
        save_state(state)


@bot.command(name="test_announce")
async def test_announce(ctx):
    if not is_owner(ctx):
        await ctx.reply("У тебя нет доступа к этой команде.")
        return

    await ctx.reply("Отправляю тестовое объявление...")
    success, result = await publish_announcement()
    await ctx.reply(result)


@bot.command(name="announce_now")
async def announce_now(ctx):
    if not is_owner(ctx):
        await ctx.reply("У тебя нет доступа к этой команде.")
        return

    await ctx.reply("Публикую объявление сейчас...")
    success, result = await publish_announcement()
    await ctx.reply(result)


@bot.command(name="announce_status")
async def announce_status(ctx):
    if not is_owner(ctx):
        await ctx.reply("У тебя нет доступа к этой команде.")
        return

    channel = bot.get_channel(ANNOUNCE_CHANNEL_ID)

    text = (
        f"Бот работает.\n"
        f"Канал ID: `{ANNOUNCE_CHANNEL_ID}`\n"
        f"Канал найден: `{channel is not None}`\n"
        f"Файл текста найден: `{os.path.exists(MESSAGE_FILE)}`\n"
        f"Картинка найдена: `{os.path.exists(IMAGE_FILE)}`\n"
        f"Расписание: понедельник 18:00 по Алматы"
    )

    await ctx.reply(text)


if not DISCORD_TOKEN:
    raise RuntimeError("DISCORD_TOKEN не найден. Проверь файл .env")

if ANNOUNCE_CHANNEL_ID == 0:
    raise RuntimeError("ANNOUNCE_CHANNEL_ID не найден. Проверь файл .env")

bot.run(DISCORD_TOKEN)