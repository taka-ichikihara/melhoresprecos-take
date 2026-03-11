import logging

import httpx

from bot.price_engine import PriceAlert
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


def _format_text(alert: PriceAlert, description: str) -> str:
    source_label = _SOURCE_LABELS.get(alert.offer.source, alert.offer.source.capitalize())
    price_fmt = f"R$ {alert.current_price:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    lines = [
        "🛍️ *NOVA OFERTA ENCONTRADA*\n",
        f"*{alert.offer.name}*",
    ]
    if description:
        lines.append(f"_{description}_")
    lines += [
        "",
        f"💰 *{price_fmt}*",
        "",
        f"*Loja:* {alert.offer.store}",
        f"*Via:* {source_label}",
        f"\n{alert.offer.url}",
    ]
    return "\n".join(lines)


def _headers() -> dict:
    return {"apikey": EVOLUTION_API_KEY, "Content-Type": "application/json"}


def _base_url() -> str:
    return EVOLUTION_BASE_URL.rstrip("/")


async def send_whatsapp_alert(alert: PriceAlert, description: str = "") -> None:
    text = _format_text(alert, description)

    # Tentativa 1: foto + caption
    if alert.offer.image_url:
        try:
            _send_media(alert.offer.image_url, text)
            logger.info(f"[WhatsApp] Alerta com foto enviado: {alert.offer.name[:40]}")
            return
        except Exception as e:
            logger.warning(f"[WhatsApp] Foto falhou, tentando texto: {e}")

    # Tentativa 2: texto com link embutido
    try:
        _send_text(text)
        logger.info(f"[WhatsApp] Alerta texto enviado: {alert.offer.name[:40]}")
    except Exception as e:
        logger.error(f"[WhatsApp] Falha total ao enviar alerta: {e}")


def _send_media(image_url: str, caption: str) -> None:
    url = f"{_base_url()}/message/sendMedia/{EVOLUTION_INSTANCE}"
    payload = {
        "number": WHATSAPP_GROUP_JID,
        "mediatype": "image",
        "mimetype": "image/jpeg",
        "media": image_url,
        "caption": caption,
    }
    resp = httpx.post(url, json=payload, headers=_headers(), timeout=15)
    resp.raise_for_status()


def _send_text(text: str) -> None:
    url = f"{_base_url()}/message/sendText/{EVOLUTION_INSTANCE}"
    payload = {
        "number": WHATSAPP_GROUP_JID,
        "text": text,
    }
    resp = httpx.post(url, json=payload, headers=_headers(), timeout=15)
    resp.raise_for_status()
