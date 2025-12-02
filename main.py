import asyncio
import logging
import os
from aiohttp import web
from aiogram import Bot, Dispatcher
from config import BOT_TOKEN
from database import init_db
from bot_handlers import router
from screener import run_screener

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# --- ФЕЙКОВЫЙ СЕРВЕР ДЛЯ KOYEB/RENDER ---
async def health_check(request):
    return web.Response(text="BOT IS RUNNING. STAY HARD.")

async def start_dummy_server():
    app = web.Application()
    app.add_routes([web.get('/', health_check)])
    runner = web.AppRunner(app)
    await runner.setup()
    # Koyeb и Render автоматически дают порт в переменной PORT, либо используем 8000
    port = int(os.environ.get("PORT", 8000))
    site = web.TCPSite(runner, '0.0.0.0', port)
    await site.start()
    logger.info(f"🌍 Dummy server started on port {port}")

# --- MAIN ---
async def main():
    # 1. Запуск БД
    await init_db()
    
    # 2. Инициализация бота
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(router)
    
    # 3. Запуск фоновых задач
    screener_task = asyncio.create_task(run_screener(bot))
    server_task = asyncio.create_task(start_dummy_server()) # <-- Чтобы Koyeb не убил нас
    
    try:
        logger.info("🚀 REKT SCANNER STARTED ON KOYEB")
        # 4. Запуск бота (Polling)
        # ВАЖНО: handle_signals=False, чтобы не конфликтовать с aiohttp
        await dp.start_polling(bot, handle_signals=False) 
    except Exception as e:
        logger.error(f"Main error: {e}")
    finally:
        logger.info("🛑 Shutting down...")
        screener_task.cancel()
        await bot.session.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        pass