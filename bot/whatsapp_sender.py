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


def _fmt_price(value: float) -> str:
    return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _format_text(alert: PriceAlert, description: str) -> str:
    source_label = _SOURCE_LABELS.get(alert.offer.source, alert.offer.source.capitalize())
    price_fmt = _fmt_price(alert.current_price)

    lines = [
        "🛍️ *NOVA OFERTA ENCONTRADA*\n",
        f"*{alert.offer.name}*",
    ]
    if description:
        lines.append(f"_{description}_")

    lines += [
        "",
        f"💰 *{price_fmt}*",
        f"*Melhor loja:* {alert.offer.store}",
        f"*Via:* {source_label}",
    ]

    # Comparação entre as demais lojas encontradas
    other_offers = [o for o in alert.all_offers if o.store.lower() != alert.offer.store.lower()]
    if other_offers:
        lines.append("\n📊 *Comparação de preços:*")
        lines.append(f"  ✅ {alert.offer.store}: *{price_fmt}* ← mais barato")
        for o in other_offers[:4]:
            lines.append(f"  • {o.store}: {_fmt_price(o.price)}")

    lines.append(f"\n{alert.offer.url}")
    return "\n".join(lines)


def _headers() -> dict:
    return {"apikey": EVOLUTION_API_KEY, "Content-Type": "application/json"}


def _base_url() -> str:
    return EVOLUTION_BASE_URL.rstrip("/")


async def send_whatsapp_alert(alert: PriceAlert, description: str = "") -> None:
    text = _format_text(alert, description)

    try:
        _send_text(text)
        logger.info(f"[WhatsApp] Alerta enviado: {alert.offer.name[:40]}")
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
