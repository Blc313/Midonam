from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler
from database import get_user, create_support_message, get_support_message, reply_support_message
from keyboards import cancel_keyboard, support_reply_keyboard
from config import ADMIN_ID

WAITING_SUPPORT_MESSAGE = 10
WAITING_ADMIN_REPLY = 11


async def support_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    db_user = await get_user(user.id)

    if not db_user:
        await update.message.reply_text("⚠️ لطفاً ابتدا /start را بزنید.")
        return ConversationHandler.END

    await update.message.reply_text(
        "☎️ <b>پشتیبانی</b>\n\n"
        "پیام خود را بنویسید و ارسال کنید.\n"
        "تیم پشتیبانی در اسرع وقت پاسخ خواهد داد.",
        parse_mode="HTML",
        reply_markup=cancel_keyboard(),
    )
    return WAITING_SUPPORT_MESSAGE


async def receive_support_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    message_text = update.message.text

    if not message_text:
        await update.message.reply_text(
            "⚠️ لطفاً پیام خود را به صورت متنی ارسال کنید.",
            reply_markup=cancel_keyboard(),
        )
        return WAITING_SUPPORT_MESSAGE

    message_id = await create_support_message(user.id, message_text)

    await update.message.reply_text(
        "✅ پیام شما با موفقیت ارسال شد!\n"
        "تیم پشتیبانی در اسرع وقت پاسخ خواهد داد."
    )

    db_user = await get_user(user.id)
    username_text = f"@{db_user['username']}" if db_user["username"] else "ندارد"

    await context.bot.send_message(
        chat_id=ADMIN_ID,
        text=(
            f"📩 <b>پیام پشتیبانی جدید</b>\n\n"
            f"🔢 شماره پیام: <b>#{message_id}</b>\n"
            f"👤 نام: <b>{db_user['name']}</b>\n"
            f"🆔 یوزرنیم: {username_text}\n"
            f"📱 آیدی: <code>{user.id}</code>\n\n"
            f"💬 پیام:\n{message_text}"
        ),
        parse_mode="HTML",
        reply_markup=support_reply_keyboard(message_id),
    )

    return ConversationHandler.END


async def reply_support_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.from_user.id != ADMIN_ID:
        await query.answer("⛔ شما دسترسی ندارید.", show_alert=True)
        return ConversationHandler.END

    message_id = int(query.data.split("_")[-1])
    context.user_data["reply_to_message_id"] = message_id

    support_msg = await get_support_message(message_id)
    if not support_msg:
        await query.edit_message_caption("⚠️ پیام یافت نشد.")
        return ConversationHandler.END

    await context.bot.send_message(
        chat_id=ADMIN_ID,
        text=(
            f"↩️ <b>پاسخ به پیام #{message_id}</b>\n\n"
            f"👤 کاربر: <b>{support_msg['name']}</b>\n"
            f"💬 پیام اصلی:\n<i>{support_msg['message']}</i>\n\n"
            "پاسخ خود را بنویسید:"
        ),
        parse_mode="HTML",
        reply_markup=cancel_keyboard(),
    )
    return WAITING_ADMIN_REPLY


async def receive_admin_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return ConversationHandler.END

    reply_text = update.message.text
    message_id = context.user_data.get("reply_to_message_id")

    if not message_id:
        await update.message.reply_text("⚠️ خطایی رخ داد. لطفاً دوباره امتحان کنید.")
        return ConversationHandler.END

    support_msg = await get_support_message(message_id)
    if not support_msg:
        await update.message.reply_text("⚠️ پیام یافت نشد.")
        return ConversationHandler.END

    await reply_support_message(message_id, reply_text)

    await context.bot.send_message(
        chat_id=support_msg["user_id"],
        text=(
            f"📬 <b>پاسخ پشتیبانی</b>\n\n"
            f"پیام شما بررسی شد:\n"
            f"<i>{support_msg['message']}</i>\n\n"
            f"💬 پاسخ:\n{reply_text}"
        ),
        parse_mode="HTML",
    )

    await update.message.reply_text(
        f"✅ پاسخ به کاربر <b>{support_msg['name']}</b> ارسال شد.",
        parse_mode="HTML",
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
