
import os
import random
import asyncio
from datetime import datetime, timedelta

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackQueryHandler, ContextTypes, filters
)

TOKEN = os.getenv("BOT_TOKEN")

materials = {}
questions = {}

SUBJECTS = ["🧬 Биология", "🧪 Химия", "📚 Тарих"]

def menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(s, callback_data="subject_" + s)]
        for s in SUBJECTS
    ] + [
        [InlineKeyboardButton("📝 Тест", callback_data="test")],
        [InlineKeyboardButton("🗂 Карточкалар", callback_data="cards")],
        [InlineKeyboardButton("🔁 Қайталау", callback_data="review")]
    ])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🤍 Сәлем! Мен Baymax Study Bot-мын!\n\n"
        "Маған материалыңды жібер. Мен оны жаттауға көмектесемін!",
        reply_markup=menu()
    )

async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    data = q.data
    uid = q.from_user.id

    if data.startswith("subject_"):
        subject = data.replace("subject_", "")
        context.user_data["subject"] = subject
        await q.message.reply_text(
            f"{subject} таңдалды!\n"
            "Енді маған осы пәннен мәтін немесе конспект жібер."
        )

    elif data == "test":
        text = materials.get(uid, "")
        if not text:
            await q.message.reply_text("Алдымен маған материал жібер 🤍")
            return
        parts = [x.strip() for x in text.split(".") if len(x.strip()) > 15]
        if not parts:
            await q.message.reply_text("Материалды толығырақ жібер.")
            return
        sentence = random.choice(parts)
        await q.message.reply_text(
            "📝 Сұрақ:\n\n" + sentence +
            "\n\nОсы ақпаратты өз сөзіңмен түсіндіріп көр!"
        )

    elif data == "cards":
        text = materials.get(uid, "")
        if not text:
            await q.message.reply_text("Алдымен материал жібер.")
            return
        parts = [x.strip() for x in text.split(".") if len(x.strip()) > 15]
        if not parts:
            await q.message.reply_text("Материалды толығырақ жібер.")
            return
        await q.message.reply_text(
            "🗂 ЖАТТАУ КАРТОЧКАСЫ\n\n" +
            "\n\n".join(f"Карточка {i+1}:\n{p}" for i, p in enumerate(parts[:10]))
        )

    elif data == "review":
        text = materials.get(uid, "")
        if text:
            await q.message.reply_text(
                "🔁 Қайталау уақыты!\n\n" + text[:3500]
            )
        else:
            await q.message.reply_text("Қайталау үшін алдымен материал жібер.")

async def receive(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    text = update.message.text

    materials[uid] = materials.get(uid, "") + "\n" + text

    await update.message.reply_text(
        "🤍 Материалыңды қабылдадым!\n\n"
        "Енді мәзірден тест немесе карточкаларды таңда.",
        reply_markup=menu()
    )

async def main():
    if not TOKEN:
        raise ValueError("BOT_TOKEN орнатылмаған!")

    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, receive))

    print("Baymax іске қосылды!")
    await app.initialize()
    await app.start()
    await app.updater.start_polling()
    await asyncio.Event().wait()

if __name__ == "__main__":
    asyncio.run(main())
