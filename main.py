import logging
import aiosqlite

from datetime import datetime, timezone

from telegram import Update
from telegram.ext import (
    Application,
    TypeHandler,
)

from config import settings
from database import (
    init_db,
    save_user,
    save_connection,
    get_connection_owner,
    get_trial_status,
)
from bot import register_handlers


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger("NO_ALIBI")


async def post_init(application):
    await init_db()
    logger.info("NO ALIBI database initialized")


async def has_access(user_id):
    trial = await get_trial_status(user_id)

    if trial["active"]:
        return True

    async with aiosqlite.connect(
        settings.database_path
    ) as db:
        cursor = await db.execute(
            """
            SELECT expires_at
            FROM subscriptions
            WHERE user_id = ?
            AND status = 'active'
            """,
            (user_id,)
        )

        row = await cursor.fetchone()

    if not row or not row[0]:
        return False

    expires = datetime.fromisoformat(row[0])

    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)

    return datetime.now(timezone.utc) < expires


async def handle_update(update: Update, context):
    connection = update.business_connection

    if connection:
        user_id = connection.user_chat_id

        await save_user(user_id)

        await save_connection(
            connection.id,
            user_id,
            connection.is_enabled
        )

        if connection.is_enabled:
            await context.bot.send_message(
                chat_id=user_id,
                text=(
                    "✅ Аккаунт успешно подключён к NO ALIBI!\n\n"
                    "Ваш личный архив готов к работе."
                )
            )
        else:
            await context.bot.send_message(
                chat_id=user_id,
                text="⚠️ Подключение NO ALIBI отключено."
            )

        return

    message = (
        update.business_message
        or update.edited_business_message
    )

    if message:
        connection_id = message.business_connection_id

        user_id = await get_connection_owner(connection_id)

        if not user_id or not await has_access(user_id):
            return

        content = message.text or message.caption or ""
        media_type = None
        file_id = None

        if message.photo:
            media_type = "photo"
            file_id = message.photo[-1].file_id
        elif message.video:
            media_type = "video"
            file_id = message.video.file_id
        elif message.document:
            media_type = "document"
            file_id = message.document.file_id
        elif message.audio:
            media_type = "audio"
            file_id = message.audio.file_id

        async with aiosqlite.connect(
            settings.database_path
        ) as db:
            await db.execute(
                """
                INSERT OR REPLACE INTO archive (
                    user_id,
                    business_connection_id,
                    chat_id,
                    message_id,
                    media_type,
                    file_id,
                    content,
                    caption
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    connection_id,
                    message.chat.id,
                    message.message_id,
                    media_type,
                    file_id,
                    content,
                    message.caption or ""
                )
            )
            await db.commit()

        return

    deleted = update.deleted_business_messages

    if deleted:
        connection_id = deleted.business_connection_id

        user_id = await get_connection_owner(connection_id)

        if not user_id or not await has_access(user_id):
            return

        async with aiosqlite.connect(
            settings.database_path
        ) as db:
            for message_id in deleted.message_ids:
                cursor = await db.execute(
                    """
                    SELECT media_type, file_id, content
                    FROM archive
                    WHERE business_connection_id = ?
                    AND chat_id = ?
                    AND message_id = ?
                    AND user_id = ?
                    """,
                    (
                        connection_id,
                        deleted.chat.id,
                        message_id,
                        user_id
                    )
                )

                row = await cursor.fetchone()

                if not row:
                    continue

                media_type, file_id, content = row

                text = (
                    "🗑 Удалённое сообщение:\n"
                    + (content or "Медиафайл")
                )

                try:
                    if media_type == "photo" and file_id:
                        await context.bot.send_photo(
                            chat_id=user_id,
                            photo=file_id,
                            caption=text[:1024]
                        )

                    elif media_type == "video" and file_id:
                        await context.bot.send_video(
                            chat_id=user_id,
                            video=file_id,
                            caption=text[:1024]
                        )

                    elif media_type == "document" and file_id:
                        await context.bot.send_document(
                            chat_id=user_id,
                            document=file_id,
                            caption=text[:1024]
                        )

                    elif media_type == "audio" and file_id:
                        await context.bot.send_audio(
                            chat_id=user_id,
                            audio=file_id,
                            caption=text[:1024]
                        )

                    else:
                        await context.bot.send_message(
                            chat_id=user_id,
                            text=text
                        )

                except Exception:
                    logger.exception(
                        "Failed to send archived message"
                    )


def main():
    if not settings.bot_token:
        raise RuntimeError("BOT_TOKEN не найден")

    app = (
        Application.builder()
        .token(settings.bot_token)
        .post_init(post_init)
        .build()
    )

    register_handlers(app)

    app.add_handler(
        TypeHandler(Update, handle_update),
        group=1
    )

    app.run_polling(
        allowed_updates=[
            "message",
            "callback_query",
            "business_connection",
            "business_message",
            "edited_business_message",
            "deleted_business_messages"
        ]
    )


if __name__ == "__main__":
    main()
