import logging

import httpx

from bot.zoom_scraper import Offer
from config import (
    EVOLUTION_API_KEY,
    EVOLUTION_BASE_URL,
    EVOLUTION_INSTANCE,
    WHATSAPP_GROUP_JID,
)

logger = logging.getLogger(__name__)


_SOURCE_LABELS = {
    "zoom": "Zoom.com.br",
    "mercadolivre": "Mercado Livre",
    "kabum": "KaBuM!",
}


def _fmt_price(value: float) -> str:
    return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _format_text(offer: Offer) -> str:
    source_label = _SOURCE_LABELS.get(offer.source, offer.source.capitalize())
    price_fmt = _fmt_price(offer.price)

    lines = [
        "🛍️ *MELHOR PREÇO ENCONTRADO*\n",
        f"*{offer.name}*",
        "",
        f"💰 *{price_fmt}*",
        f"*Loja:* {offer.store}",
        f"*Via:* {source_label}",
        f"\n{offer.url}",
    ]
    return "\n".join(lines)


def _headers() -> dict:
    return {"apikey": EVOLUTION_API_KEY, "Content-Type": "application/json"}


def _base_url() -> str:
    return EVOLUTION_BASE_URL.rstrip("/")


async def send_whatsapp_alert(offer: Offer) -> None:
    text = _format_text(offer)
    try:
        _send_text(text)
        logger.info(f"[WhatsApp] Alerta enviado: {offer.name[:40]}")
    except Exception as e:
        logger.error(f"[WhatsApp] Falha ao enviar alerta: {e}")


def _send_text(text: str) -> None:
    url = f"{_base_url()}/message/sendText/{EVOLUTION_INSTANCE}"
    payload = {
        "number": WHATSAPP_GROUP_JID,
        "text": text,
    }
    resp = httpx.post(url, json=payload, headers=_headers(), timeout=15)
    resp.raise_for_status()
