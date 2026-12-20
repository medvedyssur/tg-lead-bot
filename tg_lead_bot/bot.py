from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from .config import load_settings
from .handlers import build_router
from .storage import init_db


async def run() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    settings = load_settings()
    if not settings.bot_token:
        raise RuntimeError("BOT_TOKEN is not configured. Copy .env.example to .env and fill BOT_TOKEN.")

    init_db(settings.db_path)
    bot = Bot(token=settings.bot_token)
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(build_router(settings))
    await dp.start_polling(bot)


def main() -> None:
    asyncio.run(run())
