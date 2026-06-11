import asyncio
import logging
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ConversationHandler,
    filters,
)

from config import BOT_TOKEN, ADMIN_ID
from database import init_db
from handlers.start import start_handler, admin_panel_handler
from handlers.invite import invite_handler, coins_handler
from handlers.free_config import free_config_handler
from handlers.rules import rules_handler
from handlers.my_orders import my_orders_handler
from handlers.shop import (
    shop_handler,
    payment_done_callback,
    receive_receipt,
    WAITING_RECEIPT,
)
from handlers.support import (
    support_handler,
    receive_support_message,
    reply_support_callback,
    receive_admin_reply,
    cancel_handler as support_cancel,
    WAITING_SUPPORT_MESSAGE,
    WAITING_ADMIN_REPLY,
)
from handlers.admin import (
    pending_orders_handler,
    approve_order_callback,
    receive_vpn_config,
    reject_order_callback,
    receive_reject_reason,
    stats_handler,
    payment_settings_handler,
    receive_card_number,
    receive_card_owner,
    edit_rules_handler,
    receive_rules,
    add_free_config_handler,
    receive_free_config,
    configs_status_handler,
    broadcast_handler,
    receive_broadcast,
    cancel_handler as admin_cancel,
    back_to_user_menu,
    WAITING_VPN_CONFIG,
    WAITING_REJECT_REASON,
    WAITING_CARD_NUMBER,
    WAITING_CARD_OWNER,
    WAITING_RULES,
    WAITING_FREE_CONFIG,
    WAITING_BROADCAST,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


def is_admin(user_id: int) -> bool:
    return user_id == ADMIN_ID


def build_application() -> Application:
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start_handler))
    app.add_handler(CommandHandler("admin", admin_panel_handler))

    shop_conv = ConversationHandler(
        entry_points=[
            MessageHandler(filters.Regex("^💳 خرید اشتراک$"), shop_handler),
        ],
        states={
            WAITING_RECEIPT: [
                CallbackQueryHandler(payment_done_callback, pattern="^paid$"),
                CallbackQueryHandler(
                    lambda u, c: ConversationHandler.END,
                    pattern="^cancel$",
                ),
                MessageHandler(filters.PHOTO, receive_receipt),
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    lambda u, c: u.message.reply_text(
                        "⚠️ لطفاً تصویر رسید را ارسال کنید."
                    ),
                ),
            ],
        },
        fallbacks=[
            CallbackQueryHandler(
                lambda u, c: ConversationHandler.END, pattern="^cancel$"
            )
        ],
        allow_reentry=True,
    )

    support_conv = ConversationHandler(
        entry_points=[
            MessageHandler(filters.Regex("^☎️ پشتیبانی$"), support_handler),
        ],
        states={
            WAITING_SUPPORT_MESSAGE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_support_message),
            ],
        },
        fallbacks=[
            CallbackQueryHandler(support_cancel, pattern="^cancel$"),
        ],
        allow_reentry=True,
    )

    admin_reply_conv = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(reply_support_callback, pattern="^reply_support_"),
        ],
        states={
            WAITING_ADMIN_REPLY: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND & filters.User(ADMIN_ID),
                    receive_admin_reply,
                ),
            ],
        },
        fallbacks=[
            CallbackQueryHandler(support_cancel, pattern="^cancel$"),
        ],
        allow_reentry=True,
    )

    approve_conv = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(approve_order_callback, pattern="^approve_"),
        ],
        states={
            WAITING_VPN_CONFIG: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND & filters.User(ADMIN_ID),
                    receive_vpn_config,
                ),
            ],
        },
        fallbacks=[
            CallbackQueryHandler(admin_cancel, pattern="^cancel$"),
        ],
        allow_reentry=True,
    )

    reject_conv = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(reject_order_callback, pattern="^reject_"),
        ],
        states={
            WAITING_REJECT_REASON: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND & filters.User(ADMIN_ID),
                    receive_reject_reason,
                ),
            ],
        },
        fallbacks=[
            CallbackQueryHandler(admin_cancel, pattern="^cancel$"),
        ],
        allow_reentry=True,
    )

    payment_settings_conv = ConversationHandler(
        entry_points=[
            MessageHandler(
                filters.Regex("^⚙️ تنظیمات پرداخت$") & filters.User(ADMIN_ID),
                payment_settings_handler,
            ),
        ],
        states={
            WAITING_CARD_NUMBER: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND & filters.User(ADMIN_ID),
                    receive_card_number,
                ),
            ],
            WAITING_CARD_OWNER: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND & filters.User(ADMIN_ID),
                    receive_card_owner,
                ),
            ],
        },
        fallbacks=[
            CallbackQueryHandler(admin_cancel, pattern="^cancel$"),
        ],
        allow_reentry=True,
    )

    rules_edit_conv = ConversationHandler(
        entry_points=[
            MessageHandler(
                filters.Regex("^📝 ویرایش قوانین$") & filters.User(ADMIN_ID),
                edit_rules_handler,
            ),
        ],
        states={
            WAITING_RULES: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND & filters.User(ADMIN_ID),
                    receive_rules,
                ),
            ],
        },
        fallbacks=[
            CallbackQueryHandler(admin_cancel, pattern="^cancel$"),
        ],
        allow_reentry=True,
    )

    add_config_conv = ConversationHandler(
        entry_points=[
            MessageHandler(
                filters.Regex("^➕ افزودن کانفیگ رایگان$") & filters.User(ADMIN_ID),
                add_free_config_handler,
            ),
        ],
        states={
            WAITING_FREE_CONFIG: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND & filters.User(ADMIN_ID),
                    receive_free_config,
                ),
            ],
        },
        fallbacks=[
            CallbackQueryHandler(admin_cancel, pattern="^cancel$"),
        ],
        allow_reentry=True,
    )

    broadcast_conv = ConversationHandler(
        entry_points=[
            MessageHandler(
                filters.Regex("^📣 ارسال پیام همگانی$") & filters.User(ADMIN_ID),
                broadcast_handler,
            ),
        ],
        states={
            WAITING_BROADCAST: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND & filters.User(ADMIN_ID),
                    receive_broadcast,
                ),
            ],
        },
        fallbacks=[
            CallbackQueryHandler(admin_cancel, pattern="^cancel$"),
        ],
        allow_reentry=True,
    )

    app.add_handler(shop_conv)
    app.add_handler(support_conv)
    app.add_handler(admin_reply_conv)
    app.add_handler(approve_conv)
    app.add_handler(reject_conv)
    app.add_handler(payment_settings_conv)
    app.add_handler(rules_edit_conv)
    app.add_handler(add_config_conv)
    app.add_handler(broadcast_conv)

    app.add_handler(MessageHandler(filters.Regex("^🎁 دریافت کانفیگ رایگان$"), free_config_handler))
    app.add_handler(MessageHandler(filters.Regex("^👥 دعوت دوستان$"), invite_handler))
    app.add_handler(MessageHandler(filters.Regex("^💰 موجودی سکه$"), coins_handler))
    app.add_handler(MessageHandler(filters.Regex("^📦 سفارش‌های من$"), my_orders_handler))
    app.add_handler(MessageHandler(filters.Regex("^📜 قوانین$"), rules_handler))

    app.add_handler(
        MessageHandler(
            filters.Regex("^📋 سفارش‌های در انتظار$") & filters.User(ADMIN_ID),
            pending_orders_handler,
        )
    )
    app.add_handler(
        MessageHandler(
            filters.Regex("^👥 آمار کاربران$") & filters.User(ADMIN_ID),
            stats_handler,
        )
    )
    app.add_handler(
        MessageHandler(
            filters.Regex("^📊 وضعیت کانفیگ‌ها$") & filters.User(ADMIN_ID),
            configs_status_handler,
        )
    )
    app.add_handler(
        MessageHandler(
            filters.Regex("^🔙 منوی کاربری$") & filters.User(ADMIN_ID),
            back_to_user_menu,
        )
    )

    return app


async def main():
    await init_db()
    logger.info("دیتابیس راه‌اندازی شد.")

    app = build_application()
    logger.info("ربات در حال اجرا است...")

    await app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    asyncio.run(main())
