import logging
import random

from telegram import Bot

from bot.description_generator import generate_description
from bot.kabum_scraper import search_kabum
from bot.ml_scraper import search_ml
from bot.price_engine import process_offers
from bot.product_discovery import discover_new_products
from bot.telegram_sender import send_alert
from bot.whatsapp_sender import send_whatsapp_alert
from bot.zoom_scraper import search_zoom
from config import SHOPEE_ENABLED, TELEGRAM_CHANNEL, WHATSAPP_ENABLED
from db.database import add_monitored_product, get_monitored_products

logger = logging.getLogger(__name__)


def _get_scrapers() -> list:
    scrapers = [
        ("zoom", search_zoom),
        ("mercadolivre", search_ml),
        ("kabum", search_kabum),
    ]
    if SHOPEE_ENABLED:
        from bot.shopee_scraper import search_shopee
        scrapers.append(("shopee", search_shopee))
    return scrapers


async def run_cycle(bot: Bot) -> None:
    products = get_monitored_products()
    scrapers = _get_scrapers()
    logger.info(f"[Ciclo] Iniciando - {len(products)} produtos / {len(scrapers)} fontes")
    alerts_sent = 0

    shuffled_products = random.sample(products, len(products))
    random.shuffle(scrapers)

    for product in shuffled_products:
        for source_name, scraper_fn in scrapers:
            try:
                # Shopee é async, demais são sync
                if source_name == "shopee":
                    offers = await scraper_fn(product["search_term"])
                else:
                    offers = scraper_fn(product["search_term"])

                logger.debug(
                    f"[Ciclo] {product['name'][:30]} / {source_name}: {len(offers)} ofertas"
                )
                new_alerts = process_offers(offers)

                for alert in new_alerts:
                    description = generate_description(alert.offer.name)

                    # Telegram (sempre)
                    await send_alert(bot, TELEGRAM_CHANNEL, alert)
                    logger.info(f"[Ciclo] Telegram: {alert.offer.name[:40]}")

                    # WhatsApp (se habilitado)
                    if WHATSAPP_ENABLED:
                        try:
                            await send_whatsapp_alert(alert, description)
                        except Exception as e:
                            logger.error(f"[Ciclo] WhatsApp falhou: {e}")

                    alerts_sent += 1

            except Exception as e:
                logger.error(
                    f"[Ciclo] Erro em '{product['name'][:30]}' / {source_name}: {e}"
                )

    logger.info(f"[Ciclo] Concluido - {alerts_sent} alertas enviados")


async def run_discovery() -> None:
    """Descobre novos produtos eletrônicos e adiciona ao monitoramento."""
    logger.info("[Discovery] Iniciando ciclo de descoberta...")
    new_products = discover_new_products()
    added = 0
    for p in new_products:
        if add_monitored_product(p["name"], p["search_term"], p.get("source", "discovery")):
            added += 1
            logger.info(f"[Discovery] + {p['name'][:60]}")
    logger.info(f"[Discovery] Concluido - {added} novos produtos adicionados")
