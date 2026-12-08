
from datetime import datetime, timedelta, timezone

import aiosqlite

from config import settings


PLANS = {
    "free": {
        "days": settings.free_days,
        "price": 0,
    },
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


async def activate_subscription(user_id: int, plan: str):
    if plan not in PLANS:
        raise ValueError("Unknown subscription plan")

    days = PLANS[plan]["days"]

    now = datetime.now(timezone.utc)

    async with aiosqlite.connect(
        settings.database_path
    ) as db:
        async with db.execute(
            """
            SELECT expires_at
            FROM subscriptions
            WHERE user_id = ?
            """,
            (user_id,)
        ) as cursor:
            row = await cursor.fetchone()

        start = now

        if row and row[0]:
            try:
                current_expiry = datetime.fromisoformat(row[0])

                if current_expiry > now:
                    start = current_expiry

            except ValueError:
                pass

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
            (
                user_id,
                plan,
                expires_at.isoformat()
            )
        )

        await db.commit()

    return expires_at


async def check_subscription(user_id: int) -> bool:
    async with aiosqlite.connect(
        settings.database_path
    ) as db:
        async with db.execute(
            """
            SELECT expires_at, status
            FROM subscriptions
            WHERE user_id = ?
            """,
            (user_id,)
        ) as cursor:
            row = await cursor.fetchone()

    if not row:
        return False

    expires_at, status = row

    if status != "active":
        return False

    try:
        expiry = datetime.fromisoformat(expires_at)
    except (ValueError, TypeError):
        return False

    if expiry <= datetime.now(timezone.utc):
        async with aiosqlite.connect(
            settings.database_path
        ) as db:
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
    async with aiosqlite.connect(
        settings.database_path
    ) as db:
        async with db.execute(
            """
            SELECT plan, expires_at, status
            FROM subscriptions
            WHERE user_id = ?
            """,
            (user_id,)
        ) as cursor:
            return await cursor.fetchone()
