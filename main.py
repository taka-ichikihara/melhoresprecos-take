import asyncio
import logging
import sys

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from telegram import Bot

from bot.scheduler import run_cycle, run_discovery
from config import CHECK_INTERVAL_MINUTES, SHOPEE_ENABLED, TELEGRAM_TOKEN
from db import database as db
from products import PRODUCTS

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
    db.seed_monitored_products(PRODUCTS)
    logger.info(f"Produtos monitorados: {db.count_monitored_products()}")

    # Inicializa browser Playwright (Shopee)
    if SHOPEE_ENABLED:
        from bot.shopee_scraper import init_browser
        await init_browser()

    bot = Bot(token=TELEGRAM_TOKEN)
    bot_info = await bot.get_me()
    logger.info(f"Bot conectado: @{bot_info.username}")

    sources = ["Zoom", "Mercado Livre", "KaBuM!"]
    if SHOPEE_ENABLED:
        sources.append("Shopee")
    logger.info(f"Fontes ativas: {', '.join(sources)}")

    scheduler = AsyncIOScheduler()
    scheduler.add_job(run_cycle, trigger="interval", minutes=CHECK_INTERVAL_MINUTES, args=[bot], id="price_check")
    scheduler.add_job(run_discovery, trigger="interval", hours=12, id="product_discovery")
    scheduler.start()
    logger.info(f"Scheduler iniciado - preco a cada {CHECK_INTERVAL_MINUTES}min / discovery a cada 12h")

    logger.info("Executando primeiro ciclo de precos...")
    await run_cycle(bot)

    logger.info("Executando primeiro ciclo de discovery...")
    await run_discovery()

    try:
        await asyncio.Event().wait()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Encerrando bot...")
        if SHOPEE_ENABLED:
            from bot.shopee_scraper import close_browser
            await close_browser()
        scheduler.shutdown()
        logger.info("Bot encerrado.")


if __name__ == "__main__":
    asyncio.run(main())
