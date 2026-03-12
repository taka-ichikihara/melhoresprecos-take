import hashlib
import logging

from bot.zoom_scraper import Offer
from db import database as db

logger = logging.getLogger(__name__)


class PriceAlert:
    __slots__ = ("offer", "previous_price", "current_price", "is_new", "all_offers")

    def __init__(
        self,
        offer: Offer,
        previous_price: float,
        current_price: float,
        is_new: bool = False,
        all_offers: list | None = None,
    ) -> None:
        self.offer = offer
        self.previous_price = previous_price
        self.current_price = current_price
        self.is_new = is_new
        self.all_offers = all_offers or []

    def __repr__(self) -> str:
        return (
            f"PriceAlert({self.offer.name!r}, "
            f"R${self.current_price:.2f} @ {self.offer.store}, "
            f"{len(self.all_offers)} lojas comparadas)"
        )


def _best_per_store(offers: list[Offer]) -> list[Offer]:
    """Retorna o menor preço de cada loja, ordenado do mais barato ao mais caro."""
    best: dict[str, Offer] = {}
    for o in offers:
        key = o.store.lower()
        if key not in best or o.price < best[key].price:
            best[key] = o
    return sorted(best.values(), key=lambda o: o.price)


def process_product_offers(search_term: str, all_offers: list[Offer]) -> "PriceAlert | None":
    """
    Compara ofertas de TODAS as lojas para um produto.
    Encontra o mais barato e alerta somente se este produto ainda não foi enviado.
    """
    if not all_offers:
        return None

    product_id = hashlib.md5(search_term.encode()).hexdigest()

    if db.was_alert_sent(product_id):
        return None

    ranked = _best_per_store(all_offers)
    cheapest = ranked[0]

    db.save_price(
        product_id, cheapest.price, cheapest.name, cheapest.url, cheapest.store, cheapest.source
    )
    db.mark_alert_sent(product_id)

    logger.info(
        f"[Engine] Novo: {cheapest.name[:50]} — R${cheapest.price:.2f} @ {cheapest.store} "
        f"({len(ranked)} lojas comparadas)"
    )

    return PriceAlert(cheapest, cheapest.price, cheapest.price, is_new=True, all_offers=ranked)
