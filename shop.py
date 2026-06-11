from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler
from database import get_user, create_order, get_setting
from keyboards import confirm_payment_keyboard, cancel_keyboard
from config import PRODUCT_NAME, PRODUCT_PRICE, PRODUCT_FEATURES, ADMIN_ID

WAITING_RECEIPT = 1


async def shop_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    db_user = await get_user(user.id)

    if not db_user:
        await update.message.reply_text("⚠️ لطفاً ابتدا /start را بزنید.")
        return ConversationHandler.END

    features_text = "\n".join(PRODUCT_FEATURES)
    card_number = await get_setting("card_number")
    card_owner = await get_setting("card_owner")

    text = (
        f"💳 <b>خرید اشتراک VPN</b>\n\n"
        f"📦 <b>{PRODUCT_NAME}</b>\n"
        f"💰 قیمت: <b>{PRODUCT_PRICE}</b>\n\n"
        f"✨ <b>ویژگی‌ها:</b>\n{features_text}\n\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"💳 <b>اطلاعات پرداخت:</b>\n"
        f"🏦 شماره کارت:\n<code>{card_number}</code>\n"
        f"👤 نام صاحب کارت: <b>{card_owner}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n\n"
        f"پس از واریز مبلغ، روی دکمه زیر کلیک کنید:"
    )

    await update.message.reply_text(
        text,
        parse_mode="HTML",
        reply_markup=confirm_payment_keyboard(),
    )
    return WAITING_RECEIPT


async def payment_done_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "cancel":
        await query.edit_message_text("❌ عملیات لغو شد.")
        return ConversationHandler.END

    await query.edit_message_text(
        "📸 <b>ارسال رسید پرداخت</b>\n\n"
        "لطفاً تصویر رسید یا اسکرین‌شات پرداخت خود را ارسال کنید:",
        parse_mode="HTML",
        reply_markup=cancel_keyboard(),
    )
    return WAITING_RECEIPT


async def receive_receipt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user

    if not update.message.photo:
        await update.message.reply_text(
            "⚠️ لطفاً تصویر رسید را ارسال کنید (نه فایل یا متن).",
            reply_markup=cancel_keyboard(),
        )
        return WAITING_RECEIPT

    photo_id = update.message.photo[-1].file_id
    order_id = await create_order(user.id, photo_id)

    await update.message.reply_text(
        f"✅ <b>سفارش شما ثبت شد!</b>\n\n"
        f"🔢 شماره سفارش: <b>#{order_id}</b>\n"
        f"⏳ وضعیت: <b>در انتظار تایید</b>\n\n"
        f"پس از بررسی توسط ادمین، کانفیگ VPN برای شما ارسال خواهد شد.\n"
        f"⏱ معمولاً ظرف چند ساعت بررسی می‌شود.",
        parse_mode="HTML",
    )

    db_user = await get_user(user.id)
    username_text = f"@{db_user['username']}" if db_user["username"] else "ندارد"

    from keyboards import order_action_keyboard
    await context.bot.send_photo(
        chat_id=ADMIN_ID,
        photo=photo_id,
        caption=(
            f"🔔 <b>سفارش جدید دریافت شد!</b>\n\n"
            f"🔢 شماره سفارش: <b>#{order_id}</b>\n"
            f"👤 نام: <b>{db_user['name']}</b>\n"
            f"🆔 یوزرنیم: {username_text}\n"
            f"📱 آیدی: <code>{user.id}</code>\n"
            f"📦 محصول: <b>{PRODUCT_NAME}</b>\n"
            f"💰 مبلغ: <b>{PRODUCT_PRICE}</b>"
        ),
        parse_mode="HTML",
        reply_markup=order_action_keyboard(order_id),
    )

    return ConversationHandler.END


async def cancel_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query:
        await query.answer()
        await query.edit_message_text("❌ عملیات لغو شد.")
    else:
        await update.message.reply_text("❌ عملیات لغو شد.")
    return ConversationHandler.END
