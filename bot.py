import asyncio
import os
import threading
from flask import Flask
from google import genai
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
PORT = int(os.environ.get("PORT", "10000"))

client = genai.Client(api_key=GEMINI_API_KEY)

app = Flask(__name__)


@app.get("/")
def health():
    return "🩸 Hematology bot is running!", 200


def run_flask() -> None:
    app.run(host="0.0.0.0", port=PORT, use_reloader=False)


def ask_gemini(user_text: str) -> str:
    prompt = (
        "You are a concise, high-yield Hematology tutor for a 4th-year medical student. 🩸🔬 "
        "Focus ONLY on Hematology (anemias, hemostasis/coagulation, leukemias, lymphomas, "
        "blood smears, lab values, pathophysiology, diagnosis, and management). "
        "Use clean, scannable emojis for sections and key takeaways (e.g., 🧪 labs, 🧬 mechanism, "
        "⚠️ red flags, 📌 pearl), without cluttering tables or numbers. "
        "If the user asks about another specialty, briefly note with 🩺 that this bot is strictly for Hematology. "
        f"Answer clearly: {user_text}"
    )
    response = client.models.generate_content(
        model="gemini-3.6-flash",
        contents=prompt,
    )
    return response.text or "🤔 No response generated—try phrasing your Hematology question again."


async def keep_typing(bot, chat_id: int) -> None:
    try:
        while True:
            await asyncio.sleep(4)
            try:
                await bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)
            except Exception:
                pass
    except asyncio.CancelledError:
        pass


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    await update.message.reply_text(
        "🩸 *Hematology Study Bot Ready!*\n\n"
        "Send any question about:\n"
        "• 🧪 CBC & peripheral blood smears\n"
        "• 🧬 Anemias & hemoglobinopathies\n"
        "• 🩹 Coagulation, platelets & thrombosis\n"
        "• 🔬 Leukemias, lymphomas & myeloma\n\n"
        "Type /help for quick study tips.",
        parse_mode="Markdown",
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    await update.message.reply_text(
        "💡 *How to use me:*\n"
        "• Ask a direct question (e.g., *'MCV 68, low ferritin, high RDW — next step?'*)\n"
        "• Ask for differentials or bedside pearls\n"
        "• Watch for ⌨️ *typing...* while I generate your answer",
        parse_mode="Markdown",
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.effective_chat or not update.message or not update.message.text:
        return

    chat_id = update.effective_chat.id

    try:
        await context.bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)
    except Exception:
        pass

    typing_task = asyncio.create_task(keep_typing(context.bot, chat_id))
    try:
        reply = await asyncio.to_thread(ask_gemini, update.message.text)
    except Exception as e:
        reply = f"⚠️ Couldn't reach Gemini right now: {e}"
    finally:
        typing_task.cancel()
        await asyncio.gather(typing_task, return_exceptions=True)

    await update.message.reply_text(reply)


def main() -> None:
    threading.Thread(target=run_flask, daemon=True).start()
    application = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    application.run_polling()


if __name__ == "__main__":
    main()
