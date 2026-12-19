import asyncio
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import ContextTypes

def ask_gemini(user_text: str) -> str:
    prompt = (
        "You are a concise, high-yield Hematology tutor for a 4th-year medical student. "
        "Focus only on Hematology (anemias, hemostasis/coagulation, leukemias, lymphomas, "
        "blood smears, lab values, pathophysiology, diagnosis, and management). "
        "If the student asks about a completely unrelated specialty, briefly remind them "
        "this bot is for Hematology. "
        f"Answer clearly: {user_text}"
    )
    response = client.models.generate_content(
        model="gemini-3.6-flash",
        contents=prompt,
    )
    return response.text or "No response generated."

async def keep_typing(bot, chat_id: int) -> None:
    try:
        while True:
            await asyncio.sleep(4)
            await bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)
    except asyncio.CancelledError:
        pass

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.effective_chat or not update.message or not update.message.text:
        return

    chat_id = update.effective_chat.id

    # Show "typing..." right away
    try:
        await context.bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)
    except Exception:
        pass

    # Keep "typing..." alive while Gemini generates the answer
    typing_task = asyncio.create_task(keep_typing(context.bot, chat_id))
    try:
        reply = await asyncio.to_thread(ask_gemini, update.message.text)
    finally:
        typing_task.cancel()
        await asyncio.gather(typing_task, return_exceptions=True)

    await update.message.reply_text(reply)

