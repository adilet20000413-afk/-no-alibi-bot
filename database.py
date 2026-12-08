
import aiosqlite

from datetime import datetime, timedelta, timezone

from config import settings


def now_utc():
    return datetime.now(timezone.utc)


async def init_db():
    settings.database_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    async with aiosqlite.connect(settings.database_path) as db:

        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                is_active INTEGER DEFAULT 1,
                trial_started_at TEXT,
                trial_expires_at TEXT,
                trial_used INTEGER DEFAULT 0
            )
        """)

        cursor = await db.execute("PRAGMA table_info(users)")
        columns = [row[1] for row in await cursor.fetchall()]

        migrations = {
            "trial_started_at": "TEXT",
            "trial_expires_at": "TEXT",
            "trial_used": "INTEGER DEFAULT 0"
        }

        for name, field_type in migrations.items():
            if name not in columns:
                await db.execute(
                    f"ALTER TABLE users ADD COLUMN {name} {field_type}"
                )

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

        # Мурда катталган колдонуучуларга бир жолку сыноо мөөнөтү
        # берилет. Кайра берилбеши үчүн базага сакталат.
        start = now_utc()
        expiry = start + timedelta(days=settings.free_days)

        await db.execute("""
            UPDATE users
            SET trial_started_at = ?,
                trial_expires_at = ?,
                trial_used = 1
            WHERE trial_used = 0
              AND trial_expires_at IS NULL
        """, (start.isoformat(), expiry.isoformat()))

        await db.commit()


async def save_user(user_id, username=None):
    async with aiosqlite.connect(settings.database_path) as db:

        cursor = await db.execute(
            "SELECT trial_used FROM users WHERE user_id = ?",
            (user_id,)
        )
        existing = await cursor.fetchone()

        if existing is None:
            start = now_utc()
            expiry = start + timedelta(days=settings.free_days)

            await db.execute("""
                INSERT INTO users (
                    user_id,
                    username,
                    trial_started_at,
                    trial_expires_at,
                    trial_used
                )
                VALUES (?, ?, ?, ?, 1)
            """, (
                user_id,
                username,
                start.isoformat(),
                expiry.isoformat()
            ))

        else:
            await db.execute("""
                UPDATE users
                SET username = ?
                WHERE user_id = ?
            """, (username, user_id))

        await db.commit()


async def get_trial_status(user_id):
    async with aiosqlite.connect(settings.database_path) as db:
        cursor = await db.execute("""
            SELECT trial_used, trial_expires_at
            FROM users
            WHERE user_id = ?
        """, (user_id,))

        row = await cursor.fetchone()

    if not row:
        return {
            "active": False,
            "used": False,
            "expires_at": None
        }

    used, expires_at = row

    if not expires_at:
        return {
            "active": False,
            "used": bool(used),
            "expires_at": None
        }

    try:
        expiry = datetime.fromisoformat(expires_at)

        if expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)

        active = now_utc() < expiry

    except (ValueError, TypeError):
        active = False

    return {
        "active": active,
        "used": bool(used),
        "expires_at": expires_at
    }


async def save_connection(connection_id, user_id, enabled=True):
    async with aiosqlite.connect(settings.database_path) as db:

        if enabled:
            await db.execute("""
                INSERT INTO connections (
                    business_connection_id,
                    user_id,
                    status
                )
                VALUES (?, ?, 'active')
                ON CONFLICT(business_connection_id)
                DO UPDATE SET
                    user_id = excluded.user_id,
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
            SELECT user_id
            FROM connections
            WHERE business_connection_id = ?
              AND status = 'active'
        """, (connection_id,))

        row = await cursor.fetchone()

    return row[0] if row else None
