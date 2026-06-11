from telegram import Update
from telegram.ext import ContextTypes
from database import get_user
from config import BOT_USERNAME


async def invite_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    db_user = await get_user(user.id)

    if not db_user:
        await update.message.reply_text("⚠️ لطفاً ابتدا /start را بزنید.")
        return

    invite_link = f"https://t.me/{BOT_USERNAME}?start={user.id}"
    invite_count = db_user["invite_count"]
    coins = db_user["coins"]

    text = (
        "👥 <b>دعوت دوستان</b>\n\n"
        f"🔗 لینک دعوت اختصاصی شما:\n"
        f"<code>{invite_link}</code>\n\n"
        f"📊 <b>آمار شما:</b>\n"
        f"👤 تعداد دعوت‌ها: <b>{invite_count} نفر</b>\n"
        f"💰 تعداد سکه‌ها: <b>{coins} سکه</b>\n\n"
        "💡 به ازای هر دوستی که از طریق لینک شما وارد شود، "
        "<b>1 سکه</b> به حساب شما اضافه می‌شود!\n\n"
        "🎁 با <b>5 سکه</b> می‌توانید یک کانفیگ رایگان دریافت کنید."
    )

    await update.message.reply_text(text, parse_mode="HTML")


async def coins_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    db_user = await get_user(user.id)

    if not db_user:
        await update.message.reply_text("⚠️ لطفاً ابتدا /start را بزنید.")
        return

    coins = db_user["coins"]
    invite_count = db_user["invite_count"]

    text = (
        "💰 <b>موجودی سکه</b>\n\n"
        f"💎 سکه‌های شما: <b>{coins} سکه</b>\n"
        f"👥 دوستان دعوت‌شده: <b>{invite_count} نفر</b>\n\n"
        "📌 نحوه کسب سکه:\n"
        "• هر دعوت موفق = <b>1 سکه</b>\n\n"
        "🎁 با <b>5 سکه</b> می‌توانید یک کانفیگ رایگان دریافت کنید."
    )

    await update.message.reply_text(text, parse_mode="HTML")
