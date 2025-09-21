import logging
import json
import os
import asyncio
from datetime import datetime
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
)
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

# === НАСТРОЙКИ ===
TOKEN = "7960648611:AAG_eOK7wr6udWzRYO7FAOp2bERSKUBFa6A"
DATA_FILE = "schedule.json"
DAILY_HOUR = 9
DAILY_MINUTE = 0

# === ЛОГИ ===
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

# === ФУНКЦИИ ДЛЯ РАБОТЫ С ФАЙЛОМ ===
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

# === КОМАНДЫ БОТА ===
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Привет! Отправь сообщение в формате:
"
        "21.09 - встретиться с кем-то

"
        "Команды:
"
        "/расписание - показать дела на сегодня
"
        "/удалить 21.09 - удалить все дела за дату
"
        "/все - показать все даты
"
        "/help - помощь"
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📌 Команды:
"
        "/расписание - дела на сегодня
"
        "/удалить 21.09 - удалить дату
"
        "/все - показать все даты
"
        "Сообщение формата '21.09 - текст' добавит задачу."
    )

async def add_task(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    if "-" not in text:
        await update.message.reply_text("⚠️ Используй формат: 21.09 - дело")
        return
    date, task = [x.strip() for x in text.split("-", 1)]
    data = load_data()
    if date not in data:
        data[date] = []
    data[date].append(task)
    save_data(data)
    await update.message.reply_text(f"✅ Задача добавлена на {date}: {task}")

async def show_schedule(update: Update, context: ContextTypes.DEFAULT_TYPE):
    today = datetime.now().strftime("%d.%m")
    data = load_data()
    tasks = data.get(today, [])
    if tasks:
        msg = "📅 Сегодня у тебя:
" + "\n".join(f"- {t}" for t in tasks)
    else:
        msg = "Сегодня дел нет ✅"
    await update.message.reply_text(msg)

async def list_dates(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    if not data:
        await update.message.reply_text("Нет запланированных дел.")
        return
    msg = "📌 Запланированные даты:
" + "\n".join(data.keys())
    await update.message.reply_text(msg)

async def delete_task(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("⚠️ Используй: /удалить 21.09")
        return
    date = context.args[0]
    data = load_data()
    if date in data:
        del data[date]
        save_data(data)
        await update.message.reply_text(f"🗑 Дела на {date} удалены.")
    else:
        await update.message.reply_text("Такой даты нет.")

async def remind(context: ContextTypes.DEFAULT_TYPE):
    today = datetime.now().strftime("%d.%m")
    data = load_data()
    tasks = data.get(today, [])
    if tasks:
        msg = "🌞 Доброе утро! Сегодня:
" + "\n".join(f"- {t}" for t in tasks)
    else:
        msg = "🌞 Доброе утро! Сегодня дел нет ✅"
    for chat_id in context.application.chat_data.keys():
        try:
            await context.bot.send_message(chat_id=chat_id, text=msg)
        except Exception as e:
            logger.error(f"Ошибка отправки напоминания: {e}")

# === ОСНОВНОЙ ЗАПУСК ===
async def main():
    application = Application.builder().token(TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("расписание", show_schedule))
    application.add_handler(CommandHandler("удалить", delete_task))
    application.add_handler(CommandHandler("все", list_dates))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, add_task))

    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        lambda: application.job_queue.run_once(remind, 0),
        CronTrigger(hour=DAILY_HOUR, minute=DAILY_MINUTE)
    )
    scheduler.start()

    logger.info("Бот запущен...")
    await application.run_polling()

if __name__ == "__main__":
    asyncio.run(main())
