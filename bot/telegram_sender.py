import logging

from telegram import Bot, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.error import TelegramError

from bot.price_engine import PriceAlert

logger = logging.getLogger(__name__)


_SOURCE_LABELS = {
    "zoom": "Zoom.com.br",
    "mercadolivre": "Mercado Livre",
    "kabum": "KaBuM!",
}


def _fmt_price(value: float) -> str:
    return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _format_message(alert: PriceAlert) -> str:
    source_label = _SOURCE_LABELS.get(alert.offer.source, alert.offer.source.capitalize())
    price_fmt = _fmt_price(alert.current_price)

    lines = [
        "🛍️ <b>NOVA OFERTA ENCONTRADA</b>\n",
        f"<b>{alert.offer.name}</b>\n",
        f"💰 <b>{price_fmt}</b>",
        f"🏪 <b>Melhor loja:</b> {alert.offer.store}",
        f"📡 <b>Via:</b> {source_label}",
    ]

    # Comparação entre as demais lojas encontradas
    other_offers = [o for o in alert.all_offers if o.store.lower() != alert.offer.store.lower()]
    if other_offers:
        lines.append("\n📊 <b>Comparação de preços:</b>")
        lines.append(f"  ✅ {alert.offer.store}: <b>{price_fmt}</b> ← mais barato")
        for o in other_offers[:4]:
            lines.append(f"  • {o.store}: {_fmt_price(o.price)}")

    return "\n".join(lines)


def _build_button(url: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[InlineKeyboardButton("🔗 Ver oferta", url=url)]])


async def send_alert(bot: Bot, channel_id: str, alert: PriceAlert) -> None:
    text = _format_message(alert)
    reply_markup = _build_button(alert.offer.url)

    # Telegram busca a imagem direto do CDN da loja — não passa pelo VPS
    if alert.offer.image_url:
        try:
            await bot.send_photo(
                chat_id=channel_id,
                photo=alert.offer.image_url,
                caption=text,
                reply_markup=reply_markup,
                parse_mode="HTML",
            )
            logger.info(f"[Telegram] Alerta com foto enviado: {alert.offer.name[:40]}")
            return
        except TelegramError as e:
            logger.warning(f"[Telegram] Foto falhou, enviando texto: {e}")

    try:
        await bot.send_message(
            chat_id=channel_id,
            text=text,
            reply_markup=reply_markup,
            parse_mode="HTML",
        )
        logger.info(f"[Telegram] Alerta texto enviado: {alert.offer.name[:40]}")
    except TelegramError as e:
        logger.error(f"[Telegram] Falha ao enviar alerta: {e}")
