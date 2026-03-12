import logging
import random

from telegram import Bot

from bot.description_generator import generate_description
from bot.kabum_scraper import search_kabum
from bot.ml_scraper import search_ml
from bot.price_engine import process_product_offers
from bot.product_discovery import discover_new_products
from bot.telegram_sender import send_alert
from bot.whatsapp_sender import send_whatsapp_alert
from bot.zoom_scraper import search_zoom
from config import TELEGRAM_CHANNEL, WHATSAPP_ENABLED
from db.database import add_monitored_product, get_monitored_products

logger = logging.getLogger(__name__)

SCRAPERS = [
    ("zoom", search_zoom),
    ("mercadolivre", search_ml),
    ("kabum", search_kabum),
]

MAX_ALERTS_PER_CYCLE = 10  # 10 alertas por ciclo para rotação mais rápida


async def run_cycle(bot: Bot) -> None:
    products = get_monitored_products()
    logger.info(f"[Ciclo] Iniciando - {len(products)} produtos / {len(SCRAPERS)} fontes")
    alerts_sent = 0

    shuffled_products = random.sample(products, len(products))

    for product in shuffled_products:
        if alerts_sent >= MAX_ALERTS_PER_CYCLE:
            logger.info(f"[Ciclo] Limite de {MAX_ALERTS_PER_CYCLE} alertas atingido, parando")
            break

        # Coleta ofertas de TODAS as fontes para este produto
        all_offers = []
        scrapers = list(SCRAPERS)
        random.shuffle(scrapers)

        for source_name, scraper_fn in scrapers:
            try:
                offers = scraper_fn(product["search_term"])
                logger.debug(
                    f"[Ciclo] {product['name'][:30]} / {source_name}: {len(offers)} ofertas"
                )
                all_offers.extend(offers)
            except Exception as e:
                logger.error(
                    f"[Ciclo] Erro em '{product['name'][:30]}' / {source_name}: {e}"
                )

        # Compara entre todas as lojas e alerta apenas com o mais barato
        alert = process_product_offers(product["search_term"], all_offers)

        if alert:
            description = generate_description(alert.offer.name)

            await send_alert(bot, TELEGRAM_CHANNEL, alert)
            logger.info(f"[Ciclo] Telegram: {alert.offer.name[:40]}")

            if WHATSAPP_ENABLED:
                try:
                    await send_whatsapp_alert(alert, description)
                except Exception as e:
                    logger.error(f"[Ciclo] WhatsApp falhou: {e}")

            alerts_sent += 1

    logger.info(f"[Ciclo] Concluido - {alerts_sent} alertas enviados")


async def run_discovery() -> None:
    logger.info("[Discovery] Iniciando ciclo de descoberta...")
    new_products = discover_new_products()
    added = 0
    for p in new_products:
        if add_monitored_product(p["name"], p["search_term"], p.get("source", "discovery")):
            added += 1
            logger.info(f"[Discovery] + {p['name'][:60]}")
    logger.info(f"[Discovery] Concluido - {added} novos produtos adicionados")
