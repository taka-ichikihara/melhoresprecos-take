import logging

from bot.zoom_scraper import Offer
from db import database as db

logger = logging.getLogger(__name__)


class PriceAlert:
    __slots__ = ("offer", "previous_price", "current_price")

    def __init__(self, offer: Offer, previous_price: float, current_price: float) -> None:
        self.offer = offer
        self.previous_price = previous_price
        self.current_price = current_price

    @property
    def discount_pct(self) -> float:
        return round((1 - self.current_price / self.previous_price) * 100, 1)

    def __repr__(self) -> str:
        return (
            f"PriceAlert({self.offer.name!r}, "
            f"{self.previous_price} -> {self.current_price}, "
            f"-{self.discount_pct}%)"
        )


def process_offers(offers: list[Offer]) -> list[PriceAlert]:
    """
    Compara preços recebidos com histórico no DB.
    Retorna lista de alertas a disparar.

    Regras:
    - Primeira aparição → salvar, NÃO alertar
    - Preço caiu + alerta não enviado → alertar
    - Preço subiu ou igual → atualizar DB, limpar sent_alerts
    """
    alerts: list[PriceAlert] = []

    for offer in offers:
        offer_id = db.generate_offer_id(offer.url)

        try:
            last_price = db.get_last_price(offer_id)

            if last_price is None:
                # Primeira aparição — só salvar, sem alerta
                db.save_price(
                    offer_id, offer.price, offer.name, offer.url, offer.store, offer.source
                )
                logger.debug(f"[Engine] Novo produto registrado: {offer.name[:40]}")
                continue

            if offer.price < last_price:
                if not db.was_alert_sent(offer_id):
                    db.save_price(
                        offer_id, offer.price, offer.name, offer.url, offer.store, offer.source
                    )
                    db.mark_alert_sent(offer_id)
                    alerts.append(PriceAlert(offer, last_price, offer.price))
                    logger.info(
                        f"[Engine] Queda detectada: {offer.name[:40]} "
                        f"R${last_price} -> R${offer.price}"
                    )
                else:
                    logger.debug(f"[Engine] Alerta ja enviado para: {offer.name[:40]}")
            else:
                # Preço igual ou subiu → atualizar DB e resetar alerta
                db.save_price(
                    offer_id, offer.price, offer.name, offer.url, offer.store, offer.source
                )
                db.clear_alert(offer_id)

        except Exception as e:
            logger.error(f"[Engine] Erro ao processar '{offer.name[:40]}': {e}")

    return alerts
