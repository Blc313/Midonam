from telegram import Update
from telegram.ext import ContextTypes
from database import get_user, deduct_coins, get_random_free_config
from config import COINS_FOR_FREE_CONFIG


async def free_config_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    db_user = await get_user(user.id)

    if not db_user:
        await update.message.reply_text("⚠️ لطفاً ابتدا /start را بزنید.")
        return

    coins = db_user["coins"]

    if coins < COINS_FOR_FREE_CONFIG:
        needed = COINS_FOR_FREE_CONFIG - coins
        text = (
            "❌ <b>سکه کافی ندارید</b>\n\n"
            f"💰 موجودی فعلی: <b>{coins} سکه</b>\n"
            f"🎯 نیاز به: <b>{COINS_FOR_FREE_CONFIG} سکه</b>\n"
            f"📉 کمبود: <b>{needed} سکه</b>\n\n"
            "👥 برای کسب سکه، دوستان خود را دعوت کنید!\n"
            "هر دعوت موفق = 1 سکه"
        )
        await update.message.reply_text(text, parse_mode="HTML")
        return

    config = await get_random_free_config()

    if not config:
        await update.message.reply_text(
            "⚠️ در حال حاضر کانفیگ رایگانی موجود نیست.\n"
            "لطفاً بعداً دوباره امتحان کنید یا با پشتیبانی تماس بگیرید."
        )
        return

    success = await deduct_coins(user.id, COINS_FOR_FREE_CONFIG)
    if not success:
        await update.message.reply_text("⚠️ خطایی رخ داد. لطفاً دوباره امتحان کنید.")
        return

    text = (
        f"🎁 <b>کانفیگ رایگان شما</b>\n\n"
        f"✅ <b>{COINS_FOR_FREE_CONFIG} سکه</b> از موجودی شما کسر شد.\n\n"
        f"📋 کانفیگ شما:\n"
        f"<code>{config['config_text']}</code>\n\n"
        "⚠️ این کانفیگ فقط برای استفاده شخصی است."
    )
    await update.message.reply_text(text, parse_mode="HTML")
