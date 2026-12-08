import aiosqlite
from config import settings


async def init_db():
    settings.database_path.parent.mkdir(parents=True, exist_ok=True)

    async with aiosqlite.connect(settings.database_path) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                is_active INTEGER DEFAULT 1
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS connections (
                business_connection_id TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                status TEXT DEFAULT 'active',
                connected_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS archive (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                business_connection_id TEXT NOT NULL,
                chat_id INTEGER NOT NULL,
                message_id INTEGER NOT NULL,
                media_type TEXT,
                file_id TEXT,
                content TEXT,
                caption TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(business_connection_id, chat_id, message_id)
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

        await db.commit()


async def save_user(user_id, username=None):
    async with aiosqlite.connect(settings.database_path) as db:
        await db.execute("""
            INSERT INTO users (user_id, username)
            VALUES (?, ?)
            ON CONFLICT(user_id)
            DO UPDATE SET username = excluded.username
        """, (user_id, username))
        await db.commit()


async def save_connection(connection_id, user_id, enabled=True):
    async with aiosqlite.connect(settings.database_path) as db:
        if enabled:
            await db.execute("""
                INSERT INTO connections
                (business_connection_id, user_id, status)
                VALUES (?, ?, 'active')
                ON CONFLICT(business_connection_id)
                DO UPDATE SET user_id = excluded.user_id,
                              status = 'active'
            """, (connection_id, user_id))
        else:
            await db.execute("""
                UPDATE connections
                SET status = 'inactive'
                WHERE business_connection_id = ?
            """, (connection_id,))
        await db.commit()


async def get_connection_owner(connection_id):
    async with aiosqlite.connect(settings.database_path) as db:
        cursor = await db.execute("""
            SELECT user_id FROM connections
            WHERE business_connection_id = ?
            AND status = 'active'
        """, (connection_id,))
        row = await cursor.fetchone()
        return row[0] if row else None
