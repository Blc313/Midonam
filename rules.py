from telegram import Update
from telegram.ext import ContextTypes
from database import get_setting


async def rules_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rules = await get_setting("rules")

    await update.message.reply_text(
        f"📜 <b>قوانین و مقررات</b>\n\n{rules}",
        parse_mode="HTML",
    )
