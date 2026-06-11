import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
BOT_USERNAME = os.getenv("BOT_USERNAME", "")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
DATABASE_PATH = os.getenv("DATABASE_PATH", "bot.db")

PRODUCT_NAME = "🚀 اشتراک نامحدود دو کاربره"
PRODUCT_PRICE = "400,000 تومان"
PRODUCT_FEATURES = [
    "✅ نامحدود",
    "✅ دو کاربره",
    "✅ بدون محدودیت حجم",
    "✅ تحویل دستی توسط ادمین",
]

COINS_PER_INVITE = 1
COINS_FOR_FREE_CONFIG = 5
