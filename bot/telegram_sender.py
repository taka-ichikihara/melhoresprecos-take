import logging

from telegram import Bot, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.error import TelegramError

from bot.zoom_scraper import Offer

logger = logging.getLogger(__name__)


_SOURCE_LABELS = {
    "zoom": "Zoom.com.br",
    "mercadolivre": "Mercado Livre",
    "kabum": "KaBuM!",
}


def _fmt_price(value: float) -> str:
    return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _format_message(offer: Offer) -> str:
    source_label = _SOURCE_LABELS.get(offer.source, offer.source.capitalize())
    price_fmt = _fmt_price(offer.price)

    lines = [
        "🛍️ <b>MELHOR PREÇO ENCONTRADO</b>\n",
        f"<b>{offer.name}</b>\n",
        f"💰 <b>{price_fmt}</b>",
        f"🏪 <b>Loja:</b> {offer.store}",
        f"📡 <b>Via:</b> {source_label}",
    ]
    return "\n".join(lines)


def _build_button(url: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[InlineKeyboardButton("🔗 Ver oferta", url=url)]])


async def send_alert(bot: Bot, channel_id: str, offer: Offer) -> None:
    text = _format_message(offer)
    reply_markup = _build_button(offer.url)

    if offer.image_url:
        try:
            await bot.send_photo(
                chat_id=channel_id,
                photo=offer.image_url,
                caption=text,
                reply_markup=reply_markup,
                parse_mode="HTML",
            )
            logger.info(f"[Telegram] Alerta com foto enviado: {offer.name[:40]}")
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
        logger.info(f"[Telegram] Alerta texto enviado: {offer.name[:40]}")
    except TelegramError as e:
        logger.error(f"[Telegram] Falha ao enviar alerta: {e}")
