import asyncio
import logging
import os
import sqlite3
from datetime import datetime

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command

# Вставьте ваш токен от @BotFather или задайте его в переменных окружения (Environment) хостинга
BOT_TOKEN = os.getenv("BOT_TOKEN", "9060149264:AAE5s3tMOXMiseD0JwVlpZgduM4gXB2QCfw")

# Настройка логирования, чтобы видеть события в консоли Bot-Hosting
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


# --- Работа с базой данных SQLite ---
def init_db():
    """Создаёт таблицу для хранения сообщений, если её ещё нет."""
    with sqlite3.connect("messages.db") as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                user_id INTEGER,
                username TEXT,
                full_name TEXT,
                message_text TEXT
            )
        """)


def save_message(user: types.User, text: str):
    """Записывает сообщение пользователя в базу данных."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    username = f"@{user.username}" if user.username else "нет username"
    with sqlite3.connect("messages.db") as conn:
        conn.execute(
            "INSERT INTO logs (timestamp, user_id, username, full_name, message_text) VALUES (?, ?, ?, ?, ?)",
            (timestamp, user.id, username, user.full_name, text)
        )


def get_last_messages(limit: int = 10):
    """Возвращает последние сообщения из базы."""
    with sqlite3.connect("messages.db") as conn:
        cursor = conn.execute(
            "SELECT timestamp, full_name, username, message_text FROM logs ORDER BY id DESC LIMIT ?",
            (limit,)
        )
        return cursor.fetchall()


# --- Обработчики команд и сообщений ---
@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    save_message(message.from_user, "/start")
    await message.answer(
        f"Привет, {message.from_user.first_name}! Я на связи.\n"
        "Напиши мне что-нибудь — я отвечу и сохраню сообщение в базу.\n"
        "Посмотреть последние записи: /history"
    )


@dp.message(Command("history"))
async def cmd_history(message: types.Message):
    rows = get_last_messages(10)
    if not rows:
        await message.answer("База сообщений пока пуста.")
        return

    lines = ["📋 **Последние 10 сообщений:**\n"]
    for ts, full_name, username, text in rows:
        lines.append(f"• `{ts}` | **{full_name}** ({username}): {text}")

    await message.answer("\n".join(lines), parse_mode="Markdown")


@dp.message()
async def handle_all_messages(message: types.Message):
    # Определяем текст (или тип вложения, если прислали не текст)
    text = message.text or message.caption or f"[{message.content_type}]"

    # 1. Записываем в базу SQLite
    save_message(message.from_user, text)

    # 2. Выводим в консоль хостинга
    logging.info(
        f"Сообщение от {message.from_user.full_name} (ID: {message.from_user.id}): {text}"
    )

    # 3. Автоматический ответ пользователю
    await message.answer(
        f"Спасибо за сообщение, {message.from_user.first_name}! Я его записал:\n«{text}»"
    )


# --- Запуск бота ---
async def main():
    init_db()
    # Удаляем старые вебхуки и накопившиеся за время простоя апдейты
    await bot.delete_webhook(drop_pending_updates=True)
    logging.info("Бот успешно запущен!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
