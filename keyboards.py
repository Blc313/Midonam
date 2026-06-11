from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton

def main_menu_keyboard():
    keyboard = [
        [KeyboardButton("🎁 دریافت کانفیگ رایگان"), KeyboardButton("💳 خرید اشتراک")],
        [KeyboardButton("👥 دعوت دوستان"), KeyboardButton("💰 موجودی سکه")],
        [KeyboardButton("📦 سفارش‌های من"), KeyboardButton("📜 قوانین")],
        [KeyboardButton("☎️ پشتیبانی")],
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)


def admin_menu_keyboard():
    keyboard = [
        [KeyboardButton("📋 سفارش‌های در انتظار"), KeyboardButton("👥 آمار کاربران")],
        [KeyboardButton("⚙️ تنظیمات پرداخت"), KeyboardButton("📝 ویرایش قوانین")],
        [KeyboardButton("➕ افزودن کانفیگ رایگان"), KeyboardButton("📊 وضعیت کانفیگ‌ها")],
        [KeyboardButton("📣 ارسال پیام همگانی"), KeyboardButton("🔙 منوی کاربری")],
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)


def confirm_payment_keyboard():
    keyboard = [[InlineKeyboardButton("✅ پرداخت کردم", callback_data="paid")]]
    return InlineKeyboardMarkup(keyboard)


def order_action_keyboard(order_id: int):
    keyboard = [
        [
            InlineKeyboardButton("✅ تایید سفارش", callback_data=f"approve_{order_id}"),
            InlineKeyboardButton("❌ رد سفارش", callback_data=f"reject_{order_id}"),
        ]
    ]
    return InlineKeyboardMarkup(keyboard)


def cancel_keyboard():
    keyboard = [[InlineKeyboardButton("❌ انصراف", callback_data="cancel")]]
    return InlineKeyboardMarkup(keyboard)


def support_reply_keyboard(message_id: int):
    keyboard = [
        [InlineKeyboardButton("↩️ پاسخ به این پیام", callback_data=f"reply_support_{message_id}")]
    ]
    return InlineKeyboardMarkup(keyboard)
