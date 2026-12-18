import os
import threading
from flask import Flask
from google import genai
from telegram import Update
from telegram.ext import ApplicationBuilder, ContextTypes, MessageHandler, filters

# Keys are loaded safely from Render's environment variables
TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]

client = genai.Client(api_key=GEMINI_API_KEY)

# Minimal web server so Render knows the bot is alive
app = Flask(__name__)


@app.route("/")
def health():
  return "Bot is running!"


def run_web():
  port = int(os.environ.get("PORT", 10000))
  app.run(host="0.0.0.0", port=port)


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
  user_text = update.message.text
  response = client.models.generate_content(
      model="gemini-3.6-flash",
      contents=(
          "You are a concise, high-yield medical tutor for a 4th-year med"
          f" student. Answer clearly:\n\n{user_text}"
      ),
  )
  await update.message.reply_text(response.text)


if __name__ == "__main__":
  threading.Thread(target=run_web, daemon=True).start()
  bot_app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
  bot_app.add_handler(
      MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)
  )
  bot_app.run_polling()
