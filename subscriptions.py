
from datetime import datetime, timedelta, timezone

import aiosqlite

from config import settings


PLANS = {
    "7_days": {
        "days": 7,
        "price": settings.price_7_days,
    },
    "14_days": {
        "days": 14,
        "price": settings.price_14_days,
    },
    "30_days": {
        "days": 30,
        "price": settings.price_30_days,
    },
}


def current_time():
    return datetime.now(timezone.utc)


def parse_expiry(value):
    if not value:
        return None

    try:
        expiry = datetime.fromisoformat(value)

        if expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)

        return expiry.astimezone(timezone.utc)

    except (ValueError, TypeError):
        return None


async def activate_subscription(user_id: int, plan: str):
    if plan not in PLANS:
        raise ValueError("Unknown subscription plan")

    days = PLANS[plan]["days"]
    now = current_time()

    async with aiosqlite.connect(settings.database_path) as db:
        cursor = await db.execute(
            """
            SELECT expires_at
            FROM subscriptions
            WHERE user_id = ?
            """,
            (user_id,)
        )
        row = await cursor.fetchone()

        start = now

        if row and row[0]:
            old_expiry = parse_expiry(row[0])

            if old_expiry and old_expiry > now:
                start = old_expiry

        expires_at = start + timedelta(days=days)

        await db.execute(
            """
            INSERT INTO subscriptions (
                user_id,
                plan,
                expires_at,
                status
            )
            VALUES (?, ?, ?, 'active')
            ON CONFLICT(user_id)
            DO UPDATE SET
                plan = excluded.plan,
                expires_at = excluded.expires_at,
                status = 'active'
            """,
            (user_id, plan, expires_at.isoformat())
        )

        await db.commit()

    return expires_at


async def check_subscription(user_id: int) -> bool:
    async with aiosqlite.connect(settings.database_path) as db:
        cursor = await db.execute(
            """
            SELECT expires_at, status
            FROM subscriptions
            WHERE user_id = ?
            """,
            (user_id,)
        )
        row = await cursor.fetchone()

        if not row or row[1] != "active":
            return False

        expiry = parse_expiry(row[0])

        if not expiry or expiry <= current_time():
            await db.execute(
                """
                UPDATE subscriptions
                SET status = 'expired'
                WHERE user_id = ?
                """,
                (user_id,)
            )
            await db.commit()
            return False

        return True


async def get_subscription(user_id: int):
    async with aiosqlite.connect(settings.database_path) as db:
        cursor = await db.execute(
            """
            SELECT plan, expires_at, status
            FROM subscriptions
            WHERE user_id = ?
            """,
            (user_id,)
        )
        return await cursor.fetchone()
