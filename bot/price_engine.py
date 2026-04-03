import hashlib
import logging

from bot.zoom_scraper import Offer
from db import database as db

logger = logging.getLogger(__name__)


def _best_per_store(offers: list[Offer]) -> list[Offer]:
    """Retorna o menor preço de cada loja, ordenado do mais barato ao mais caro."""
    best: dict[str, Offer] = {}
    for o in offers:
        key = o.store.lower()
        if key not in best or o.price < best[key].price:
            best[key] = o
    return sorted(best.values(), key=lambda o: o.price)


def find_best_offer(all_offers: list[Offer]) -> "Offer | None":
    """
    Retorna a oferta mais barata entre todas as fontes.
    Retorna None se não houver ofertas ou se já foi enviada.
    """
    if not all_offers:
        return None

    ranked = _best_per_store(all_offers)
    cheapest = ranked[0]

    offer_id = hashlib.md5(cheapest.url.encode()).hexdigest()
    if db.was_alert_sent(offer_id):
        return None

    db.save_price(
        offer_id, cheapest.price, cheapest.name, cheapest.url, cheapest.store, cheapest.source
    )
    db.mark_alert_sent(offer_id)
    logger.info(
        f"[Engine] Melhor oferta: {cheapest.name[:50]} — R${cheapest.price:.2f} @ {cheapest.store}"
    )
    return cheapest
