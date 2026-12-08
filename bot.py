from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)

from config import settings
from database import save_user
from subscriptions import get_subscription
from admin import admin_command, users_command


def main_menu():
    keyboard = [
        [
            InlineKeyboardButton(
                "🔗 Подключить аккаунт",
                callback_data="connect"
            )
        ],
        [
            InlineKeyboardButton(
                "📁 Мой архив",
                callback_data="archive"
            ),
            InlineKeyboardButton(
                "💳 Подписка",
                callback_data="subscription"
            )
        ],
        [
            InlineKeyboardButton(
                "⚙️ Настройки",
                callback_data="settings"
            )
        ],
        [
            InlineKeyboardButton(
                "🛡 Безопасность",
                callback_data="security"
            ),
            InlineKeyboardButton(
                "🆘 Поддержка",
                callback_data="support"
            )
        ],
    ]

    return InlineKeyboardMarkup(keyboard)


async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    user = update.effective_user

    await save_user(
        user.id,
        user.username
    )

    await update.message.reply_text(
        "👋 Добро пожаловать в NO ALIBI!\n\n"
        "Ваш личный архив медиа Telegram.\n\n"
        "Подключите аккаунт, чтобы начать.",
        reply_markup=main_menu()
    )


async def menu_callback(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id

    if query.data == "connect":
        text = (
            "🔗 ПОДКЛЮЧЕНИЕ АККАУНТА\n\n"
            "Подключение будет доступно "
            "после настройки безопасной авторизации."
        )

    elif query.data == "archive":
        text = (
            "📁 МОЙ АРХИВ\n\n"
            "Здесь будут отображаться "
            "ваши сохранённые медиафайлы."
        )

    elif query.data == "subscription":
        subscription = await get_subscription(user_id)

        if subscription:
            plan, expires, status = subscription
            text = (
                "💳 ВАША ПОДПИСКА\n\n"
                f"Тариф: {plan}\n"
                f"До: {expires}\n"
                f"Статус: {status}"
            )
        else:
            text = (
                "💳 У вас пока нет активной подписки."
            )

    elif query.data == "settings":
        text = "⚙️ Настройки пока готовятся."

    elif query.data == "security":
        text = (
            "🛡 БЕЗОПАСНОСТЬ\n\n"
            "Управление подключёнными сессиями "
            "и настройками безопасности."
        )

    elif query.data == "support":
        text = (
            "🆘 Поддержка NO ALIBI\n\n"
            "Обратитесь к администратору."
        )

    else:
        text = "Неизвестный раздел."

    await query.message.reply_text(text)


def register_handlers(app: Application):
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin_command))
    app.add_handler(CommandHandler("users", users_command))

    app.add_handler(
        CallbackQueryHandler(menu_callback)
    )

