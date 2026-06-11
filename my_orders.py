from telegram import Update
from telegram.ext import ContextTypes
from database import get_user, get_user_orders

STATUS_MAP = {
    "pending": "⏳ در انتظار تایید",
    "approved": "✅ تکمیل شده",
    "rejected": "❌ رد شده",
}


async def my_orders_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    db_user = await get_user(user.id)

    if not db_user:
        await update.message.reply_text("⚠️ لطفاً ابتدا /start را بزنید.")
        return

    orders = await get_user_orders(user.id)

    if not orders:
        await update.message.reply_text(
            "📦 <b>سفارش‌های من</b>\n\n"
            "شما هنوز هیچ سفارشی ثبت نکرده‌اید.\n"
            "برای خرید اشتراک از منوی اصلی استفاده کنید.",
            parse_mode="HTML",
        )
        return

    text = "📦 <b>سفارش‌های من</b>\n\n"

    for order in orders:
        status = STATUS_MAP.get(order["status"], order["status"])
        text += (
            f"🔢 سفارش <b>#{order['id']}</b>\n"
            f"📅 تاریخ: {order['created_at']}\n"
            f"📊 وضعیت: {status}\n"
        )
        if order["status"] == "rejected" and order["rejection_reason"]:
            text += f"❌ دلیل رد: {order['rejection_reason']}\n"
        text += "━━━━━━━━━━━━━━━\n"

    await update.message.reply_text(text, parse_mode="HTML")
