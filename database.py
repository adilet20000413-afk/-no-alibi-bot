import aiosqlite
from config import settings


async def init_db():
    settings.database_path.parent.mkdir(
        parents=True, exist_ok=True
    )

    async with aiosqlite.connect(
        settings.database_path
    ) as db:

        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active INTEGER DEFAULT 1
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS subscriptions (
                user_id INTEGER PRIMARY KEY,
                plan TEXT,
                expires_at TEXT,
                status TEXT DEFAULT 'inactive'
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS archive (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                chat_id INTEGER,
                message_id INTEGER,
                media_type TEXT,
                file_id TEXT,
                caption TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS connections (
                user_id INTEGER PRIMARY KEY,
                status TEXT DEFAULT 'disconnected',
                connected_at TIMESTAMP
            )
        """)

        await db.commit()


async def save_user(user_id, username=None):
    async with aiosqlite.connect(
        settings.database_path
    ) as db:
        await db.execute("""
            INSERT INTO users (user_id, username)
            VALUES (?, ?)
            ON CONFLICT(user_id)
            DO UPDATE SET username = excluded.username
        """, (user_id, username))
        await db.commit()


async def get_user(user_id):
    async with aiosqlite.connect(
        settings.database_path
    ) as db:
        async with db.execute(
            "SELECT * FROM users WHERE user_id = ?",
            (user_id,)
        ) as cursor:
            return await cursor.fetchone()

