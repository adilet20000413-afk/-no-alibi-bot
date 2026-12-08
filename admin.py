
import aiosqlite

from telegram import Update
from telegram.ext import ContextTypes

from config import settings


def is_admin(user_id: int) -> bool:
    return user_id == settings.admin_id


async def admin_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    user = update.effective_user

    if not user or not is_admin(user.id):
        await update.message.reply_text("Доступ запрещён.")
        return

    async with aiosqlite.connect(settings.database_path) as db:
        cursor = await db.execute("SELECT COUNT(*) FROM users")
        users_count = (await cursor.fetchone())[0]

        cursor = await db.execute("""
            SELECT COUNT(*)
            FROM subscriptions
            WHERE status = 'active'
        """)
        active_count = (await cursor.fetchone())[0]

        cursor = await db.execute("""
            SELECT COUNT(*)
            FROM subscriptions
            WHERE status = 'expired'
        """)
        expired_count = (await cursor.fetchone())[0]

        cursor = await db.execute("SELECT COUNT(*) FROM archive")
        archive_count = (await cursor.fetchone())[0]

        cursor = await db.execute("""
            SELECT COUNT(*)
            FROM connections
            WHERE status = 'active'
        """)
        connections_count = (await cursor.fetchone())[0]

    text = (
        "🛡 NO ALIBI — ПАНЕЛЬ АДМИНИСТРАТОРА\n\n"
        f"👥 Пользователи: {users_count}\n"
        f"🔗 Подключённые аккаунты: {connections_count}\n"
        f"✅ Активные подписки: {active_count}\n"
        f"⌛ Истёкшие подписки: {expired_count}\n"
        f"📁 Архивные записи: {archive_count}"
    )

    await update.message.reply_text(text)


async def users_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    user = update.effective_user

    if not user or not is_admin(user.id):
        await update.message.reply_text("Доступ запрещён.")
        return

    async with aiosqlite.connect(settings.database_path) as db:
        cursor = await db.execute("""
            SELECT user_id, username, created_at
            FROM users
            ORDER BY created_at DESC
            LIMIT 30
        """)
        users = await cursor.fetchall()

    if not users:
        await update.message.reply_text(
            "Пользователей пока нет."
        )
        return

    lines = ["👥 ПОСЛЕДНИЕ ПОЛЬЗОВАТЕЛИ\n"]

    for user_id, username, created_at in users:
        name = f"@{username}" if username else "Без username"

        lines.append(
            f"ID: {user_id}\n"
            f"{name}\n"
            f"Дата: {created_at}\n"
        )

    await update.message.reply_text("\n".join(lines))
import aiosqlite

from telegram import Update
from telegram.ext import ContextTypes

from config import settings


def is_admin(user_id: int) -> bool:
    return user_id == settings.admin_id


async def admin_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    user = update.effective_user

    if not user or not is_admin(user.id):
        await update.message.reply_text("Доступ запрещён.")
        return

    async with aiosqlite.connect(settings.database_path) as db:
        cursor = await db.execute("SELECT COUNT(*) FROM users")
        users_count = (await cursor.fetchone())[0]

        cursor = await db.execute("""
            SELECT COUNT(*)
            FROM subscriptions
            WHERE status = 'active'
        """)
        active_count = (await cursor.fetchone())[0]

        cursor = await db.execute("""
            SELECT COUNT(*)
            FROM subscriptions
            WHERE status = 'expired'
        """)
        expired_count = (await cursor.fetchone())[0]

        cursor = await db.execute("SELECT COUNT(*) FROM archive")
        archive_count = (await cursor.fetchone())[0]

        cursor = await db.execute("""
            SELECT COUNT(*)
            FROM connections
            WHERE status = 'active'
        """)
        connections_count = (await cursor.fetchone())[0]

    text = (
        "🛡 NO ALIBI — ПАНЕЛЬ АДМИНИСТРАТОРА\n\n"
        f"👥 Пользователи: {users_count}\n"
        f"🔗 Подключённые аккаунты: {connections_count}\n"
        f"✅ Активные подписки: {active_count}\n"
        f"⌛ Истёкшие подписки: {expired_count}\n"
        f"📁 Архивные записи: {archive_count}"
    )

    await update.message.reply_text(text)


async def users_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    user = update.effective_user

    if not user or not is_admin(user.id):
        await update.message.reply_text("Доступ запрещён.")
        return

    async with aiosqlite.connect(settings.database_path) as db:
        cursor = await db.execute("""
            SELECT user_id, username, created_at
            FROM users
            ORDER BY created_at DESC
            LIMIT 30
        """)
        users = await cursor.fetchall()

    if not users:
        await update.message.reply_text(
            "Пользователей пока нет."
        )
        return

    lines = ["👥 ПОСЛЕДНИЕ ПОЛЬЗОВАТЕЛИ\n"]

    for user_id, username, created_at in users:
        name = f"@{username}" if username else "Без username"

        lines.append(
            f"ID: {user_id}\n"
            f"{name}\n"
            f"Дата: {created_at}\n"
        )

    await update.message.reply_text("\n".join(lines))
