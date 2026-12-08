
import aiosqlite

from datetime import datetime, timezone

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)

from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)

from config import settings
from database import save_user, get_trial_status
from subscriptions import check_subscription, get_subscription
from admin import admin_command, users_command


PLAN_NAMES = {
    "7_days": "7 дней",
    "14_days": "14 дней",
    "30_days": "30 дней",
}


def format_date(value):
    try:
        date = datetime.fromisoformat(value)

        if date.tzinfo is None:
            date = date.replace(tzinfo=timezone.utc)

        return date.strftime("%d.%m.%Y %H:%M UTC")

    except (ValueError, TypeError):
        return "Не определено"


def main_menu():
    keyboard = [
        [InlineKeyboardButton(
            "🔗 Подключить аккаунт",
            callback_data="connect"
        )],
        [
            InlineKeyboardButton(
                "📁 Мой архив",
                callback_data="archive"
            ),
            InlineKeyboardButton(
                "💎 Подписка",
                callback_data="subscription"
            )
        ],
        [InlineKeyboardButton(
            "🛡 Безопасность",
            callback_data="security"
        )],
        [InlineKeyboardButton(
            "🆘 Поддержка",
            callback_data="support"
        )],
    ]

    return InlineKeyboardMarkup(keyboard)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user

    if not user:
        return

    await save_user(user.id, user.username)

    await update.message.reply_text(
        "👋 Добро пожаловать в NO ALIBI!\n\n"
        "Ваш личный архив Telegram.\n\n"
        "Подключите аккаунт через Telegram Business, "
        "чтобы начать работу.\n\n"
        "🔒 Ваш архив доступен только вам.",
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
            "Чтобы подключить NO ALIBI:\n\n"
            "1. Откройте настройки Telegram.\n"
            "2. Перейдите в раздел «Telegram для бизнеса».\n"
            "3. Откройте «Чат-боты».\n"
            "4. Найдите NO ALIBI и подключите его.\n"
            "5. Предоставьте необходимые разрешения.\n\n"
            "После подключения бот сообщит вам об успехе.\n\n"
            "Доступность функции зависит от возможностей "
            "Telegram Business вашего аккаунта."
        )

    elif query.data == "archive":
        async with aiosqlite.connect(settings.database_path) as db:
            cursor = await db.execute(
                "SELECT COUNT(*) FROM archive WHERE user_id = ?",
                (user_id,)
            )
            result = await cursor.fetchone()

        count = result[0] if result else 0

        text = (
            "📁 МОЙ АРХИВ\n\n"
            f"Всего сохранённых сообщений: {count}\n\n"
            "Ваш архив доступен только вам."
        )

    elif query.data == "subscription":
        paid_active = await check_subscription(user_id)

        if paid_active:
            subscription = await get_subscription(user_id)
            plan, expires_at, status = subscription

            plan_name = PLAN_NAMES.get(plan, plan)

            text = (
                "💎 ВАША ПОДПИСКА\n\n"
                "Статус: ✅ Активна\n"
                f"Тариф: {plan_name}\n"
                f"Действует до: {format_date(expires_at)}\n\n"
                "Спасибо, что пользуетесь NO ALIBI!"
            )

        else:
            trial = await get_trial_status(user_id)

            if trial["active"]:
                text = (
                    "💎 ВАША ПОДПИСКА\n\n"
                    "Статус: Бесплатный период активен.\n"
                    f"Действует до: {format_date(trial['expires_at'])}\n\n"
                    "Тарифы:\n"
                    "• 2 дня — бесплатно\n"
                    "• 7 дней — 100 сом\n"
                    "• 14 дней — 200 сом\n"
                    "• 30 дней — 300 сом"
                )

            else:
                text = (
                    "💎 ВАША ПОДПИСКА\n\n"
                    "Бесплатный период завершён.\n\n"
                    "Доступные тарифы:\n"
                    "• 7 дней — 100 сом\n"
                    "• 14 дней — 200 сом\n"
                    "• 30 дней — 300 сом\n\n"
                    "Для продления обратитесь в поддержку."
                )

    elif query.data == "security":
        text = (
            "🛡 БЕЗОПАСНОСТЬ\n\n"
            "Ваш архив предназначен только для вас.\n"
            "Не передавайте доступ к своему аккаунту "
            "и не сообщайте посторонним личные данные."
        )

    elif query.data == "support":
        text = (
            "🆘 ПОДДЕРЖКА NO ALIBI\n\n"
            "Если у вас возникли вопросы, "
            "обратитесь к администратору."
        )

    else:
        text = "Раздел не найден."

    await query.message.reply_text(
        text,
        reply_markup=main_menu()
    )


def register_handlers(app: Application):
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin_command))
    app.add_handler(CommandHandler("users", users_command))
    app.add_handler(CallbackQueryHandler(menu_callback))
