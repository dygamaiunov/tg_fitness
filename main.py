import logging
import os

from aiohttp import web
from dotenv import load_dotenv

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

from src.handlers import router

logging.basicConfig(level=logging.INFO)
load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не найден. Задай переменную окружения BOT_TOKEN")

# Render обычно даёт полный URL сервиса
BASE_URL = os.getenv("BASE_URL") or os.getenv("RENDER_EXTERNAL_URL")
if not BASE_URL:
    raise ValueError("BASE_URL не найден")

WEBHOOK_PATH = os.getenv("WEBHOOK_PATH", "/webhook")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")
if not WEBHOOK_SECRET:
    raise ValueError("WEBHOOK_SECRET не найден. Задай WEBHOOK_SECRET в переменных окружения")

WEBHOOK_URL = f"{BASE_URL}{WEBHOOK_PATH}"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())
dp.include_router(router)


async def set_commands() -> None:
    await bot.set_my_commands([
        BotCommand(command="start", description="Запуск"),
        BotCommand(command="set_profile", description="Заполнить профиль"),
        BotCommand(command="show_profile", description="Показать профиль"),
        BotCommand(command="check_progress", description="Показать прогресс"),
        BotCommand(command="log_water", description="Лог воды (мл)"),
        BotCommand(command="log_food", description="Лог еды (продукт)"),
        BotCommand(command="log_workout", description="Лог тренировки (тип + минуты)"),
    ])


async def on_startup(app: web.Application) -> None:
    await set_commands()
    # Устанавливаем webhook и секрет
    await bot.set_webhook(WEBHOOK_URL, secret_token=WEBHOOK_SECRET)


async def on_shutdown(app: web.Application) -> None:
    await bot.delete_webhook(drop_pending_updates=False)
    await bot.session.close()


async def health(request: web.Request) -> web.Response:
    return web.Response(text="ok")


def build_app() -> web.Application:
    app = web.Application()

    # endpoint для пробуждения
    app.router.add_get("/health", health)

    # endpoint webhook
    SimpleRequestHandler(
        dispatcher=dp,
        bot=bot,
        secret_token=WEBHOOK_SECRET,
    ).register(app, path=WEBHOOK_PATH)

    app.on_startup.append(on_startup)
    app.on_shutdown.append(on_shutdown)

    setup_application(app, dp, bot=bot)
    return app


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8080"))
    web.run_app(build_app(), host="0.0.0.0", port=port)
