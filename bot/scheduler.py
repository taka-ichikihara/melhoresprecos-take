import logging
import random

from telegram import Bot

from bot.description_generator import generate_description
from bot.ml_scraper import search_ml
from bot.price_engine import process_offers
from bot.telegram_sender import send_alert
from bot.whatsapp_sender import send_whatsapp_alert
from bot.zoom_scraper import search_zoom
from config import TELEGRAM_CHANNEL, WHATSAPP_ENABLED
from products import PRODUCTS

logger = logging.getLogger(__name__)


async def run_cycle(bot: Bot) -> None:
    logger.info(f"[Ciclo] Iniciando - {len(PRODUCTS)} produtos")
    alerts_sent = 0

    scrapers = [
        ("zoom", search_zoom),
        ("mercadolivre", search_ml),
    ]

    # Embaralha produtos e fontes a cada ciclo (anti-bloqueio)
    shuffled_products = random.sample(PRODUCTS, len(PRODUCTS))
    random.shuffle(scrapers)

    for product in shuffled_products:
        for source_name, scraper_fn in scrapers:
            try:
                offers = scraper_fn(product["search_term"])
                logger.debug(
                    f"[Ciclo] {product['name']} / {source_name}: {len(offers)} ofertas"
                )
                new_alerts = process_offers(offers)

                for alert in new_alerts:
                    # Gera descrição uma única vez por alerta (cacheada)
                    description = generate_description(alert.offer.name)

                    # Telegram (sempre)
                    await send_alert(bot, TELEGRAM_CHANNEL, alert)
                    logger.info(f"[Ciclo] Telegram enviado: {alert.offer.name[:40]}")

                    # WhatsApp (se habilitado)
                    if WHATSAPP_ENABLED:
                        try:
                            await send_whatsapp_alert(alert, description)
                        except Exception as e:
                            logger.error(f"[Ciclo] WhatsApp falhou: {e}")

                    alerts_sent += 1

            except Exception as e:
                logger.error(
                    f"[Ciclo] Erro em '{product['name']}' / {source_name}: {e}"
                )

    logger.info(f"[Ciclo] Concluido - {alerts_sent} alertas enviados")
