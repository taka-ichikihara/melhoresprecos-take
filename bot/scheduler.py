import logging
import random
from itertools import cycle

from telegram import Bot

from bot.kabum_scraper import search_kabum
from bot.ml_scraper import search_ml
from bot.price_engine import find_best_offer
from bot.product_discovery import DISCOVERY_TERMS
from bot.telegram_sender import send_alert
from bot.whatsapp_sender import send_whatsapp_alert
from bot.zoom_scraper import search_zoom
from config import TELEGRAM_CHANNEL, WHATSAPP_ENABLED

logger = logging.getLogger(__name__)

SCRAPERS = [
    ("zoom", search_zoom),
    ("buscape", search_ml),
    ("kabum", search_kabum),
]

# Rotação contínua pelos termos de busca — cobre todas as categorias em sequência
_term_cycle = cycle(DISCOVERY_TERMS)


async def run_cycle(bot: Bot) -> None:
    term = next(_term_cycle)
    logger.info(f"[Ciclo] Buscando: '{term}'")

    all_offers = []
    scrapers = list(SCRAPERS)
    random.shuffle(scrapers)

    for source_name, scraper_fn in scrapers:
        try:
            offers = scraper_fn(term)
            logger.debug(f"[Ciclo] {source_name}: {len(offers)} ofertas")
            all_offers.extend(offers)
        except Exception as e:
            logger.error(f"[Ciclo] Erro em {source_name}: {e}")

    offer = find_best_offer(all_offers)

    if offer:
        await send_alert(bot, TELEGRAM_CHANNEL, offer)

        if WHATSAPP_ENABLED:
            try:
                await send_whatsapp_alert(offer)
            except Exception as e:
                logger.error(f"[Ciclo] WhatsApp falhou: {e}")
    else:
        logger.info(f"[Ciclo] Nenhuma oferta nova para '{term}'")
