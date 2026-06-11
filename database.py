import aiosqlite
import asyncio
from datetime import datetime
from config import DATABASE_PATH


async def init_db():
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER UNIQUE NOT NULL,
                name TEXT NOT NULL,
                username TEXT,
                join_date TEXT NOT NULL,
                coins INTEGER DEFAULT 0,
                invite_count INTEGER DEFAULT 0,
                referrer_id INTEGER
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                status TEXT DEFAULT 'pending',
                receipt_photo_id TEXT,
                vpn_config TEXT,
                rejection_reason TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(telegram_id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS free_configs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                config_text TEXT NOT NULL,
                is_used INTEGER DEFAULT 0
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS support_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                message TEXT NOT NULL,
                admin_reply TEXT,
                created_at TEXT NOT NULL,
                replied_at TEXT,
                FOREIGN KEY (user_id) REFERENCES users(telegram_id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)
        await db.execute("""
            INSERT OR IGNORE INTO settings (key, value)
            VALUES
                ('card_number', '6037-XXXX-XXXX-XXXX'),
                ('card_owner', 'نام صاحب کارت'),
                ('rules', 'قوانین استفاده از سرویس:\n\n۱. استفاده از سرویس VPN صرفاً برای مصارف شخصی مجاز است.\n۲. فروش مجدد یا اشتراک‌گذاری با دیگران ممنوع است.\n۳. تیم پشتیبانی در ساعات اداری پاسخگو خواهد بود.\n۴. در صورت نقض قوانین، اشتراک بدون بازپرداخت لغو می‌شود.')
        """)
        await db.commit()


async def get_user(telegram_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM users WHERE telegram_id = ?", (telegram_id,)
        ) as cursor:
            return await cursor.fetchone()


async def create_user(telegram_id: int, name: str, username: str, referrer_id: int = None):
    join_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            """INSERT OR IGNORE INTO users
               (telegram_id, name, username, join_date, coins, invite_count, referrer_id)
               VALUES (?, ?, ?, ?, 0, 0, ?)""",
            (telegram_id, name, username, join_date, referrer_id),
        )
        await db.commit()


async def add_coins(telegram_id: int, amount: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "UPDATE users SET coins = coins + ? WHERE telegram_id = ?",
            (amount, telegram_id),
        )
        await db.commit()


async def deduct_coins(telegram_id: int, amount: int) -> bool:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT coins FROM users WHERE telegram_id = ?", (telegram_id,)
        ) as cursor:
            row = await cursor.fetchone()
            if not row or row["coins"] < amount:
                return False
        await db.execute(
            "UPDATE users SET coins = coins - ? WHERE telegram_id = ?",
            (amount, telegram_id),
        )
        await db.commit()
        return True


async def increment_invite_count(telegram_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "UPDATE users SET invite_count = invite_count + 1 WHERE telegram_id = ?",
            (telegram_id,),
        )
        await db.commit()


async def get_random_free_config():
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM free_configs WHERE is_used = 0 ORDER BY RANDOM() LIMIT 1"
        ) as cursor:
            row = await cursor.fetchone()
            if row:
                await db.execute(
                    "UPDATE free_configs SET is_used = 1 WHERE id = ?", (row["id"],)
                )
                await db.commit()
            return row


async def add_free_config(config_text: str):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "INSERT INTO free_configs (config_text, is_used) VALUES (?, 0)",
            (config_text,),
        )
        await db.commit()


async def create_order(user_id: int, receipt_photo_id: str) -> int:
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute(
            """INSERT INTO orders (user_id, status, receipt_photo_id, created_at)
               VALUES (?, 'pending', ?, ?)""",
            (user_id, receipt_photo_id, created_at),
        )
        await db.commit()
        return cursor.lastrowid


async def get_pending_orders():
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            """SELECT o.*, u.name, u.username
               FROM orders o JOIN users u ON o.user_id = u.telegram_id
               WHERE o.status = 'pending'
               ORDER BY o.created_at ASC"""
        ) as cursor:
            return await cursor.fetchall()


async def get_order(order_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT o.*, u.name, u.username FROM orders o JOIN users u ON o.user_id = u.telegram_id WHERE o.id = ?",
            (order_id,),
        ) as cursor:
            return await cursor.fetchone()


async def update_order_status(order_id: int, status: str, vpn_config: str = None, rejection_reason: str = None):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        if vpn_config:
            await db.execute(
                "UPDATE orders SET status = ?, vpn_config = ? WHERE id = ?",
                (status, vpn_config, order_id),
            )
        elif rejection_reason:
            await db.execute(
                "UPDATE orders SET status = ?, rejection_reason = ? WHERE id = ?",
                (status, rejection_reason, order_id),
            )
        else:
            await db.execute(
                "UPDATE orders SET status = ? WHERE id = ?", (status, order_id)
            )
        await db.commit()


async def get_user_orders(telegram_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM orders WHERE user_id = ? ORDER BY created_at DESC",
            (telegram_id,),
        ) as cursor:
            return await cursor.fetchall()


async def create_support_message(user_id: int, message: str) -> int:
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute(
            "INSERT INTO support_messages (user_id, message, created_at) VALUES (?, ?, ?)",
            (user_id, message, created_at),
        )
        await db.commit()
        return cursor.lastrowid


async def reply_support_message(message_id: int, reply: str):
    replied_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "UPDATE support_messages SET admin_reply = ?, replied_at = ? WHERE id = ?",
            (reply, replied_at, message_id),
        )
        await db.commit()


async def get_support_message(message_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT sm.*, u.name, u.username FROM support_messages sm JOIN users u ON sm.user_id = u.telegram_id WHERE sm.id = ?",
            (message_id,),
        ) as cursor:
            return await cursor.fetchone()


async def get_setting(key: str) -> str:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT value FROM settings WHERE key = ?", (key,)
        ) as cursor:
            row = await cursor.fetchone()
            return row["value"] if row else ""


async def set_setting(key: str, value: str):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value)
        )
        await db.commit()


async def get_all_users_count() -> int:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM users") as cursor:
            row = await cursor.fetchone()
            return row[0] if row else 0


async def get_all_users():
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT telegram_id FROM users") as cursor:
            return await cursor.fetchall()


async def get_free_configs_count() -> int:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM free_configs WHERE is_used = 0") as cursor:
            row = await cursor.fetchone()
            return row[0] if row else 0
