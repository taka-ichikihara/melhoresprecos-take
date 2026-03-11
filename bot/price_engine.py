import logging

from bot.zoom_scraper import Offer
from db import database as db

logger = logging.getLogger(__name__)


class PriceAlert:
    __slots__ = ("offer", "previous_price", "current_price", "is_new")

    def __init__(
        self,
        offer: Offer,
        previous_price: float,
        current_price: float,
        is_new: bool = False,
    ) -> None:
        self.offer = offer
        self.previous_price = previous_price
        self.current_price = current_price
        self.is_new = is_new

    @property
    def discount_pct(self) -> float:
        if self.previous_price <= 0:
            return 0.0
        return round((1 - self.current_price / self.previous_price) * 100, 1)

    def __repr__(self) -> str:
        tag = "NOVO" if self.is_new else f"-{self.discount_pct}%"
        return (
            f"PriceAlert({self.offer.name!r}, "
            f"{self.previous_price} -> {self.current_price}, "
            f"{tag})"
        )


def process_offers(offers: list[Offer]) -> list[PriceAlert]:
    """
    Compara preços recebidos com histórico no DB.
    Retorna alerta somente para NOVOS produtos (primeira aparição).

    Regras:
    - Primeira aparição → ALERTAR como novo produto
    - Produto já visto → atualizar preço no DB, sem alerta
    """
    alerts: list[PriceAlert] = []

    for offer in offers:
        offer_id = db.generate_offer_id(offer.url)

        try:
            last_price = db.get_last_price(offer_id)

            if last_price is None:
                # Primeiro aparição → salvar e ALERTAR como novo produto
                db.save_price(
                    offer_id, offer.price, offer.name, offer.url, offer.store, offer.source
                )
                db.mark_alert_sent(offer_id)
                alerts.append(PriceAlert(offer, offer.price, offer.price, is_new=True))
                logger.info(f"[Engine] Novo produto: {offer.name[:50]} — R${offer.price:.2f}")
            else:
                # Produto já conhecido → só atualizar preço, sem alerta
                db.save_price(
                    offer_id, offer.price, offer.name, offer.url, offer.store, offer.source
                )

        except Exception as e:
            logger.error(f"[Engine] Erro ao processar '{offer.name[:40]}': {e}")

    return alerts
