from telegram import Update
from telegram.ext import ContextTypes
from database import get_user, create_user, add_coins, increment_invite_count
from keyboards import main_menu_keyboard
from config import BOT_USERNAME, ADMIN_ID, COINS_PER_INVITE


async def start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    telegram_id = user.id
    name = user.full_name
    username = user.username or ""
    args = context.args

    existing = await get_user(telegram_id)

    referrer_id = None
    if args and args[0].isdigit():
        referrer_id = int(args[0])
        if referrer_id == telegram_id:
            referrer_id = None

    if not existing:
        await create_user(telegram_id, name, username, referrer_id)

        if referrer_id:
            referrer = await get_user(referrer_id)
            if referrer:
                await add_coins(referrer_id, COINS_PER_INVITE)
                await increment_invite_count(referrer_id)
                try:
                    await context.bot.send_message(
                        chat_id=referrer_id,
                        text=(
                            f"🎉 دوست شما <b>{name}</b> از طریق لینک دعوت شما وارد شد!\n"
                            f"💰 <b>{COINS_PER_INVITE} سکه</b> به حساب شما اضافه شد."
                        ),
                        parse_mode="HTML",
                    )
                except Exception:
                    pass

        welcome_text = (
            f"👋 سلام <b>{name}</b> عزیز!\n\n"
            "به ربات فروش اشتراک VPN خوش آمدید! 🚀\n\n"
            "از منوی زیر می‌توانید از خدمات ما استفاده کنید:"
        )
    else:
        welcome_text = (
            f"👋 خوش برگشتید <b>{name}</b> عزیز!\n\n"
            "از منوی زیر می‌توانید از خدمات ما استفاده کنید:"
        )

    await update.message.reply_text(
        welcome_text,
        parse_mode="HTML",
        reply_markup=main_menu_keyboard(),
    )


async def admin_panel_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    from keyboards import admin_menu_keyboard
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("⛔ شما دسترسی به این بخش ندارید.")
        return

    await update.message.reply_text(
        "🔐 <b>پنل مدیریت</b>\n\nبه پنل مدیریت خوش آمدید.",
        parse_mode="HTML",
        reply_markup=admin_menu_keyboard(),
    )
