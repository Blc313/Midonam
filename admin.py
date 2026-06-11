from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler
from database import (
    get_order, update_order_status, get_pending_orders, get_user,
    get_all_users_count, get_all_users, get_setting, set_setting,
    add_free_config, get_free_configs_count
)
from keyboards import admin_menu_keyboard, main_menu_keyboard, cancel_keyboard, order_action_keyboard
from config import ADMIN_ID, PRODUCT_NAME, PRODUCT_PRICE

WAITING_VPN_CONFIG = 20
WAITING_REJECT_REASON = 21
WAITING_CARD_NUMBER = 22
WAITING_CARD_OWNER = 23
WAITING_RULES = 24
WAITING_FREE_CONFIG = 25
WAITING_BROADCAST = 26


def is_admin(user_id: int) -> bool:
    return user_id == ADMIN_ID


async def pending_orders_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return

    orders = await get_pending_orders()

    if not orders:
        await update.message.reply_text(
            "📋 <b>سفارش‌های در انتظار</b>\n\n"
            "✅ هیچ سفارش در انتظاری وجود ندارد.",
            parse_mode="HTML",
            reply_markup=admin_menu_keyboard(),
        )
        return

    await update.message.reply_text(
        f"📋 <b>سفارش‌های در انتظار ({len(orders)} سفارش)</b>",
        parse_mode="HTML",
    )

    for order in orders:
        username_text = f"@{order['username']}" if order["username"] else "ندارد"
        caption = (
            f"🔢 سفارش <b>#{order['id']}</b>\n"
            f"👤 نام: <b>{order['name']}</b>\n"
            f"🆔 یوزرنیم: {username_text}\n"
            f"📱 آیدی: <code>{order['user_id']}</code>\n"
            f"📦 محصول: {PRODUCT_NAME}\n"
            f"💰 مبلغ: {PRODUCT_PRICE}\n"
            f"📅 تاریخ: {order['created_at']}"
        )
        try:
            await context.bot.send_photo(
                chat_id=ADMIN_ID,
                photo=order["receipt_photo_id"],
                caption=caption,
                parse_mode="HTML",
                reply_markup=order_action_keyboard(order["id"]),
            )
        except Exception:
            await context.bot.send_message(
                chat_id=ADMIN_ID,
                text=caption,
                parse_mode="HTML",
                reply_markup=order_action_keyboard(order["id"]),
            )


async def approve_order_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if not is_admin(query.from_user.id):
        await query.answer("⛔ دسترسی ندارید.", show_alert=True)
        return ConversationHandler.END

    order_id = int(query.data.split("_")[1])
    context.user_data["order_id"] = order_id

    order = await get_order(order_id)
    if not order:
        await query.edit_message_caption("⚠️ سفارش یافت نشد.")
        return ConversationHandler.END

    if order["status"] != "pending":
        await query.answer("این سفارش قبلاً پردازش شده.", show_alert=True)
        return ConversationHandler.END

    await context.bot.send_message(
        chat_id=ADMIN_ID,
        text=(
            f"✅ <b>تایید سفارش #{order_id}</b>\n\n"
            f"👤 کاربر: {order['name']}\n\n"
            "لطفاً متن کانفیگ VPN را وارد کنید:"
        ),
        parse_mode="HTML",
        reply_markup=cancel_keyboard(),
    )
    return WAITING_VPN_CONFIG


async def receive_vpn_config(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return ConversationHandler.END

    vpn_config = update.message.text
    order_id = context.user_data.get("order_id")

    if not order_id:
        await update.message.reply_text("⚠️ خطایی رخ داد.")
        return ConversationHandler.END

    order = await get_order(order_id)
    if not order:
        await update.message.reply_text("⚠️ سفارش یافت نشد.")
        return ConversationHandler.END

    await update_order_status(order_id, "approved", vpn_config=vpn_config)

    await context.bot.send_message(
        chat_id=order["user_id"],
        text=(
            f"🎉 <b>سفارش شما تایید شد!</b>\n\n"
            f"🔢 شماره سفارش: <b>#{order_id}</b>\n"
            f"📦 محصول: {PRODUCT_NAME}\n\n"
            f"🔑 <b>کانفیگ VPN شما:</b>\n"
            f"<code>{vpn_config}</code>\n\n"
            "⚠️ این کانفیگ فقط برای استفاده شخصی شما است."
        ),
        parse_mode="HTML",
    )

    await update.message.reply_text(
        f"✅ سفارش <b>#{order_id}</b> تایید شد و کانفیگ برای کاربر ارسال گردید.",
        parse_mode="HTML",
        reply_markup=admin_menu_keyboard(),
    )
    return ConversationHandler.END


async def reject_order_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if not is_admin(query.from_user.id):
        await query.answer("⛔ دسترسی ندارید.", show_alert=True)
        return ConversationHandler.END

    order_id = int(query.data.split("_")[1])
    context.user_data["order_id"] = order_id

    order = await get_order(order_id)
    if not order:
        await query.edit_message_caption("⚠️ سفارش یافت نشد.")
        return ConversationHandler.END

    if order["status"] != "pending":
        await query.answer("این سفارش قبلاً پردازش شده.", show_alert=True)
        return ConversationHandler.END

    await context.bot.send_message(
        chat_id=ADMIN_ID,
        text=(
            f"❌ <b>رد سفارش #{order_id}</b>\n\n"
            f"👤 کاربر: {order['name']}\n\n"
            "لطفاً دلیل رد سفارش را وارد کنید:"
        ),
        parse_mode="HTML",
        reply_markup=cancel_keyboard(),
    )
    return WAITING_REJECT_REASON


async def receive_reject_reason(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return ConversationHandler.END

    reason = update.message.text
    order_id = context.user_data.get("order_id")

    if not order_id:
        await update.message.reply_text("⚠️ خطایی رخ داد.")
        return ConversationHandler.END

    order = await get_order(order_id)
    if not order:
        await update.message.reply_text("⚠️ سفارش یافت نشد.")
        return ConversationHandler.END

    await update_order_status(order_id, "rejected", rejection_reason=reason)

    await context.bot.send_message(
        chat_id=order["user_id"],
        text=(
            f"❌ <b>سفارش شما رد شد</b>\n\n"
            f"🔢 شماره سفارش: <b>#{order_id}</b>\n"
            f"📦 محصول: {PRODUCT_NAME}\n\n"
            f"💬 دلیل رد:\n{reason}\n\n"
            "در صورت نیاز با پشتیبانی تماس بگیرید."
        ),
        parse_mode="HTML",
    )

    await update.message.reply_text(
        f"✅ سفارش <b>#{order_id}</b> رد شد و دلیل برای کاربر ارسال گردید.",
        parse_mode="HTML",
        reply_markup=admin_menu_keyboard(),
    )
    return ConversationHandler.END


async def stats_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return

    total_users = await get_all_users_count()
    free_configs_left = await get_free_configs_count()

    text = (
        "👥 <b>آمار کاربران</b>\n\n"
        f"👤 کل کاربران: <b>{total_users} نفر</b>\n"
        f"🎁 کانفیگ رایگان موجود: <b>{free_configs_left} عدد</b>"
    )
    await update.message.reply_text(text, parse_mode="HTML", reply_markup=admin_menu_keyboard())


async def payment_settings_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return

    card_number = await get_setting("card_number")
    card_owner = await get_setting("card_owner")

    await update.message.reply_text(
        f"⚙️ <b>تنظیمات پرداخت</b>\n\n"
        f"🏦 شماره کارت فعلی: <code>{card_number}</code>\n"
        f"👤 نام صاحب کارت: <b>{card_owner}</b>\n\n"
        "برای تغییر شماره کارت جدید را وارد کنید:",
        parse_mode="HTML",
        reply_markup=cancel_keyboard(),
    )
    return WAITING_CARD_NUMBER


async def receive_card_number(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return ConversationHandler.END

    card_number = update.message.text.strip()
    context.user_data["new_card_number"] = card_number

    await update.message.reply_text(
        f"✅ شماره کارت: <code>{card_number}</code>\n\n"
        "حالا نام صاحب کارت را وارد کنید:",
        parse_mode="HTML",
        reply_markup=cancel_keyboard(),
    )
    return WAITING_CARD_OWNER


async def receive_card_owner(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return ConversationHandler.END

    card_owner = update.message.text.strip()
    card_number = context.user_data.get("new_card_number", "")

    await set_setting("card_number", card_number)
    await set_setting("card_owner", card_owner)

    await update.message.reply_text(
        f"✅ <b>اطلاعات پرداخت بروز شد!</b>\n\n"
        f"🏦 شماره کارت: <code>{card_number}</code>\n"
        f"👤 نام صاحب کارت: <b>{card_owner}</b>",
        parse_mode="HTML",
        reply_markup=admin_menu_keyboard(),
    )
    return ConversationHandler.END


async def edit_rules_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return

    current_rules = await get_setting("rules")
    await update.message.reply_text(
        f"📝 <b>ویرایش قوانین</b>\n\n"
        f"قوانین فعلی:\n{current_rules}\n\n"
        "متن قوانین جدید را وارد کنید:",
        parse_mode="HTML",
        reply_markup=cancel_keyboard(),
    )
    return WAITING_RULES


async def receive_rules(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return ConversationHandler.END

    rules = update.message.text
    await set_setting("rules", rules)

    await update.message.reply_text(
        "✅ قوانین با موفقیت بروز شد.",
        reply_markup=admin_menu_keyboard(),
    )
    return ConversationHandler.END


async def add_free_config_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return

    await update.message.reply_text(
        "➕ <b>افزودن کانفیگ رایگان</b>\n\n"
        "متن کانفیگ را وارد کنید:",
        parse_mode="HTML",
        reply_markup=cancel_keyboard(),
    )
    return WAITING_FREE_CONFIG


async def receive_free_config(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return ConversationHandler.END

    config_text = update.message.text
    await add_free_config(config_text)

    free_configs_count = await get_free_configs_count()
    await update.message.reply_text(
        f"✅ کانفیگ رایگان اضافه شد!\n"
        f"📊 کل کانفیگ‌های موجود: <b>{free_configs_count} عدد</b>",
        parse_mode="HTML",
        reply_markup=admin_menu_keyboard(),
    )
    return ConversationHandler.END


async def configs_status_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return

    count = await get_free_configs_count()
    await update.message.reply_text(
        f"📊 <b>وضعیت کانفیگ‌های رایگان</b>\n\n"
        f"🎁 کانفیگ‌های موجود: <b>{count} عدد</b>",
        parse_mode="HTML",
        reply_markup=admin_menu_keyboard(),
    )


async def broadcast_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return

    await update.message.reply_text(
        "📣 <b>ارسال پیام همگانی</b>\n\n"
        "متن پیام را وارد کنید:",
        parse_mode="HTML",
        reply_markup=cancel_keyboard(),
    )
    return WAITING_BROADCAST


async def receive_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return ConversationHandler.END

    message_text = update.message.text
    users = await get_all_users()

    sent = 0
    failed = 0
    for user in users:
        try:
            await context.bot.send_message(
                chat_id=user["telegram_id"],
                text=message_text,
                parse_mode="HTML",
            )
            sent += 1
        except Exception:
            failed += 1

    await update.message.reply_text(
        f"📣 <b>پیام همگانی ارسال شد</b>\n\n"
        f"✅ ارسال موفق: {sent}\n"
        f"❌ ارسال ناموفق: {failed}",
        parse_mode="HTML",
        reply_markup=admin_menu_keyboard(),
    )
    return ConversationHandler.END


async def cancel_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query:
        await query.answer()
        await query.edit_message_text("❌ عملیات لغو شد.")
    else:
        await update.message.reply_text("❌ عملیات لغو شد.", reply_markup=admin_menu_keyboard())
    return ConversationHandler.END


async def back_to_user_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🔙 بازگشت به منوی کاربری",
        reply_markup=main_menu_keyboard(),
    )
