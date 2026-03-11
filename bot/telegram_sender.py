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


def _format_message(alert: PriceAlert) -> str:
    source_label = _SOURCE_LABELS.get(alert.offer.source, alert.offer.source.capitalize())
    price_fmt = f"R$ {alert.current_price:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return (
        f"🛍️ <b>NOVA OFERTA ENCONTRADA</b>\n\n"
        f"<b>{alert.offer.name}</b>\n\n"
        f"💰 <b>{price_fmt}</b>\n\n"
        f"🏪 <b>Loja:</b> {alert.offer.store}\n"
        f"📡 <b>Via:</b> {source_label}"
    )


def _build_button(url: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[InlineKeyboardButton("🔗 Ver oferta", url=url)]])


async def send_alert(bot: Bot, channel_id: str, alert: PriceAlert) -> None:
    caption = _format_message(alert)
    reply_markup = _build_button(alert.offer.url)

    if alert.offer.image_url:
        try:
            await bot.send_photo(
                chat_id=channel_id,
                photo=alert.offer.image_url,
                caption=caption,
                reply_markup=reply_markup,
                parse_mode="HTML",
            )
            logger.info(f"[Telegram] Alerta com foto enviado: {alert.offer.name[:40]}")
            return
        except TelegramError as e:
            logger.warning(f"[Telegram] Foto falhou, enviando texto: {e}")

    # Fallback — texto puro
    try:
        await bot.send_message(
            chat_id=channel_id,
            text=caption,
            reply_markup=reply_markup,
            parse_mode="HTML",
        )
        logger.info(f"[Telegram] Alerta texto enviado: {alert.offer.name[:40]}")
    except TelegramError as e:
        logger.error(f"[Telegram] Falha ao enviar alerta: {e}")
