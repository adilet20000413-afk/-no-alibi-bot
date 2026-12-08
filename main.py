
import os
import logging
import sqlite3
from telegram import Update
from telegram.ext import Application, TypeHandler

TOKEN = os.getenv("BOT_TOKEN")

logging.basicConfig(level=logging.INFO)

db = sqlite3.connect("archive.db")
db.execute("""
CREATE TABLE IF NOT EXISTS messages (
    connection_id TEXT,
    chat_id INTEGER,
    message_id INTEGER,
    content TEXT,
    PRIMARY KEY(connection_id, chat_id, message_id)
)
""")
db.commit()


async def handle_update(update: Update, context):
    connection = update.business_connection

    if connection:
        if connection.is_enabled:
            await context.bot.send_message(
                chat_id=connection.user_chat_id,
                text="✅ NO ALIBI аккаунтуңузга туташты!"
            )
        return

    message = update.business_message or update.edited_business_message

    if message:
        content = message.text or message.caption or ""

        if message.photo:
            content += "\n📷 Сүрөт"
        if message.video:
            content += "\n🎥 Видео"

        db.execute(
            "INSERT OR REPLACE INTO messages VALUES (?, ?, ?, ?)",
            (
                message.business_connection_id,
                message.chat_id,
                message.message_id,
                content
            )
        )
        db.commit()
        return

    deleted = update.deleted_business_messages

    if deleted:
        for message_id in deleted.message_ids:
            row = db.execute(
                """SELECT content FROM messages
                WHERE connection_id=? AND chat_id=? AND message_id=?""",
                (
                    deleted.business_connection_id,
                    deleted.chat.id,
                    message_id
                )
            ).fetchone()

            if row:
                await context.bot.send_message(
                    chat_id=deleted.chat.id,
                    text="🗑 Өчүрүлгөн билдирүү:\n" + row[0]
                )


def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN табылган жок")

    app = Application.builder().token(TOKEN).build()
    app.add_handler(TypeHandler(Update, handle_update))

    app.run_polling(
        allowed_updates=[
            "business_connection",
            "business_message",
            "edited_business_message",
            "deleted_business_messages"
        ]
    )


if __name__ == "__main__":
    main()
