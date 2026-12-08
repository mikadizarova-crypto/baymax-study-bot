
import os
import re
import random
import asyncio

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
        [InlineKeyboardButton("📝 Тест бастау", callback_data="test")],
        [InlineKeyboardButton("🗂 Карточкалар", callback_data="cards")],
        [InlineKeyboardButton("🔁 Қайталау", callback_data="review")]
    ])


def make_questions(text):
    sentences = re.split(r'(?<=[.!?])\s+', text)
    all_words = re.findall(r'\b[А-Яа-яӘәІіҢңҒғҮүҰұҚқӨөҺһA-Za-z]{4,}\b', text)

    words = list(dict.fromkeys(all_words))
    result = []

    for sentence in sentences:
        matches = list(re.finditer(
            r'\b[А-Яа-яӘәІіҢңҒғҮүҰұҚқӨөҺһA-Za-z]{4,}\b',
            sentence
        ))

        for match in matches:
            answer = match.group()
            distractors = list(dict.fromkeys(
                w for w in words if w.lower() != answer.lower()
            ))

            if len(distractors) < 3:
                continue

            options = random.sample(distractors, 3) + [answer]
            random.shuffle(options)

            question_text = (
                sentence[:match.start()] +
                "________" +
                sentence[match.end():]
            )

            result.append({
                "question": question_text,
                "answer": answer,
                "options": options
            })

    random.shuffle(result)
    return result


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🤍 Сәлем! Мен Baymax Study Bot-мын!\n\n"
        "Маған материалыңды мәтін түрінде жібер.\n"
        "Мен тек сенің материалың бойынша тест жасаймын!",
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
            f"{subject} таңдалды!\n\n"
            "Енді осы пәннен материалыңды жібер."
        )

    elif data == "test":
        text = materials.get(uid, "")

        if not text:
            await q.message.reply_text("Алдымен материал жібер 🤍")
            return

        generated = make_questions(text)

        if not generated:
            await q.message.reply_text(
                "Бұл материалдан тест құрастыруға сөздер жеткіліксіз. "
                "Толығырақ мәтін жібер."
            )
            return

        context.user_data["available_questions"] = generated
        context.user_data["waiting_count"] = True

        await q.message.reply_text(
            f"📝 {len(generated)} сұрақ дайындауға болады!\n\n"
            "Қанша сұрақ орындайсың?\n"
            "Мысалы: 5, 10, 20 немесе барлығы.\n\n"
            "Қалаған саныңды жаз."
        )

    elif data.startswith("answer_"):
        quiz = questions.get(uid)

        if not quiz:
            await q.message.reply_text("Алдымен тест баста.")
            return

        if quiz["answered"]:
            return

        selected = int(data.split("_")[1])
        current = quiz["items"][quiz["index"]]

        quiz["answered"] = True

        if current["options"][selected].lower() == current["answer"].lower():
            quiz["score"] += 1
            result = "✅ Дұрыс жауап! Жарайсың!"
        else:
            result = (
                "❌ Қате жауап.\n"
                f"Дұрыс жауап: {current['answer']}"
            )

        keyboard = InlineKeyboardMarkup([[
            InlineKeyboardButton("➡️ Келесі сұрақ", callback_data="next")
        ]])

        await q.message.edit_text(
            f"{result}\n\n"
            f"📊 Ұпай: {quiz['score']}/{quiz['index'] + 1}",
            reply_markup=keyboard
        )

    elif data == "next":
        quiz = questions.get(uid)

        if not quiz or not quiz["answered"]:
            return

        quiz["index"] += 1

        if quiz["index"] >= len(quiz["items"]):
            score = quiz["score"]
            total = len(quiz["items"])
            percent = round(score / total * 100)

            await q.message.edit_text(
                "🏆 ТЕСТ АЯҚТАЛДЫ!\n\n"
                f"📝 Барлық сұрақ: {total}\n"
                f"✅ Дұрыс: {score}\n"
                f"❌ Қате: {total - score}\n"
                f"📊 Нәтиже: {percent}%\n\n"
                "Жарайсың! 🤍"
            )
            questions.pop(uid, None)
            return

        quiz["answered"] = False
        await send_question(q.message, uid)

    elif data == "cards":
        text = materials.get(uid, "")

        if not text:
            await q.message.reply_text("Алдымен материал жібер.")
            return

        parts = [
            x.strip() for x in re.split(r'(?<=[.!?])\s+', text)
            if len(x.strip()) > 15
        ]

        await q.message.reply_text(
            "🗂 ЖАТТАУ КАРТОЧКАЛАРЫ\n\n" +
            "\n\n".join(
                f"Карточка {i+1}:\n{p}"
                for i, p in enumerate(parts[:30])
            )
        )

    elif data == "review":
        text = materials.get(uid, "")

        if text:
            await q.message.reply_text(
                "🔁 ҚАЙТАЛАУ\n\n" + text[:4000]
            )
        else:
            await q.message.reply_text(
                "Қайталау үшін алдымен материал жібер."
            )


async def send_question(message, uid):
    quiz = questions[uid]
    current = quiz["items"][quiz["index"]]

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(
            f"{letter}) {option}",
            callback_data=f"answer_{i}"
        )]
        for i, (letter, option) in enumerate(
            zip(["A", "B", "C", "D"], current["options"])
        )
    ])

    await message.reply_text(
        f"📝 СҰРАҚ {quiz['index'] + 1}/{len(quiz['items'])}\n\n"
        f"{current['question']}",
        reply_markup=keyboard
    )


async def receive(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    text = update.message.text.strip()

    if context.user_data.get("waiting_count"):
        if text.lower() in ["барлығы", "бәрі", "все", "all"]:
            count = len(context.user_data["available_questions"])
        elif text.isdigit() and int(text) > 0:
            count = int(text)
        else:
            await update.message.reply_text(
                "Сұрақ санын санмен жаз немесе «барлығы» деп жаз."
            )
            return

        available = context.user_data["available_questions"]

        if count > len(available):
            await update.message.reply_text(
                f"Бұл материалдан тек {len(available)} сұрақ "
                "құрастыруға болады. Басқа сан енгіз."
            )
            return

        items = available[:count]

        questions[uid] = {
            "items": items,
            "index": 0,
            "score": 0,
            "answered": False
        }

        context.user_data["waiting_count"] = False
        await update.message.reply_text("🤍 Тест басталды!")
        await send_question(update.message, uid)
        return

    materials[uid] = materials.get(uid, "") + "\n" + text

    await update.message.reply_text(
        "🤍 Материалың қабылданды!\n\n"
        "Енді «Тест бастау» батырмасын бас.\n"
        "Қанша сұрақ керек екенін өзің таңдайсың.",
        reply_markup=menu()
    )


async def main():
    if not TOKEN:
        raise ValueError("BOT_TOKEN орнатылмаған!")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, receive)
    )

    print("Baymax іске қосылды!")

    await app.initialize()
    await app.start()
    await app.updater.start_polling()
    await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())
