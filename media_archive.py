
import aiosqlite
from pathlib import Path
from telethon import events

from config import settings


async def archive_media(client, message, user_id):
    # Skip disappearing or protected media.
    media = message.media

    if not media:
        return None

    if getattr(message, "ttl_period", None):
        return None

    if getattr(media, "ttl_seconds", None):
        return None

    if getattr(message, "noforwards", False):
        return None

    if not (message.photo or message.video):
        return None

    archive_dir = settings.archive_path / str(user_id)
    archive_dir.mkdir(parents=True, exist_ok=True)

    file_path = await client.download_media(
        message,
        file=str(archive_dir)
    )

    if not file_path:
        return None

    media_type = "photo" if message.photo else "video"

    async with aiosqlite.connect(
        settings.database_path
    ) as db:
        await db.execute("""
            INSERT INTO archive (
                user_id,
                chat_id,
                message_id,
                media_type,
                file_id,
                caption
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            user_id,
            message.chat_id,
            message.id,
            media_type,
            str(file_path),
            message.message or ""
        ))

        await db.commit()

    return file_path


def register_archive_handler(client, user_id):

    @client.on(events.NewMessage(incoming=True))
    async def handle_new_message(event):
        if event.is_private:
            await archive_media(
                client,
                event.message,
                user_id
            )
