import asyncio
import logging
import sys

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from telegram import Bot

from bot.scheduler import run_cycle
from config import CHECK_INTERVAL_MINUTES, TELEGRAM_TOKEN
from db import database as db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(open(sys.stdout.fileno(), mode='w', encoding='utf-8', closefd=False))],
)
logger = logging.getLogger(__name__)


async def main() -> None:
    if not TELEGRAM_TOKEN:
        logger.error("TELEGRAM_TOKEN nao configurado. Configure o arquivo .env")
        sys.exit(1)

    logger.info("Inicializando banco de dados...")
    db.init()

    bot = Bot(token=TELEGRAM_TOKEN)
    bot_info = await bot.get_me()
    logger.info(f"Bot conectado: @{bot_info.username}")

    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        run_cycle,
        trigger="interval",
        minutes=CHECK_INTERVAL_MINUTES,
        args=[bot],
        id="price_check",
    )
    scheduler.start()
    logger.info(f"Scheduler iniciado - ciclos a cada {CHECK_INTERVAL_MINUTES} min")

    # Executa primeiro ciclo imediatamente
    logger.info("Executando primeiro ciclo...")
    await run_cycle(bot)

    # Mantém o bot rodando
    try:
        await asyncio.Event().wait()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Encerrando bot...")
        scheduler.shutdown()
        logger.info("Bot encerrado.")


if __name__ == "__main__":
    asyncio.run(main())
