import logging
import random

import httpx

from bot.zoom_scraper import Offer, USER_AGENTS

logger = logging.getLogger(__name__)

# API pública do MercadoLibre — domínio internacional (resolve melhor em VPS)
ML_API_URL = "https://api.mercadolibre.com/sites/MLB/search"


def search_ml(search_term: str) -> list[Offer]:
    headers = {"User-Agent": random.choice(USER_AGENTS)}
    params = {"q": search_term, "limit": 10}

    try:
        response = httpx.get(ML_API_URL, params=params, headers=headers, timeout=12)
        response.raise_for_status()
        data = response.json()
    except Exception as e:
        logger.error(f"[ML] Erro ao buscar '{search_term}': {e}")
        return []

    offers = []
    for item in data.get("results", [])[:10]:
        offer = _parse_item(item)
        if offer:
            offers.append(offer)
    return offers


def _parse_item(item: dict) -> Offer | None:
    try:
        price = float(item["price"])
        if price <= 0:
            return None

        name = item.get("title", "").strip()
        if not name:
            return None

        # permalink é a URL direta do produto — sem tracking, sem redirecionamento
        url = item.get("permalink", "")
        if not url or "mercadolivre.com.br" not in url:
            return None

        seller = item.get("seller", {}).get("nickname", "Mercado Livre")

        # Thumbnail: troca tamanho pequeno pelo maior disponível
        thumbnail = item.get("thumbnail", "")
        image_url = thumbnail.replace("/I/", "/D/").replace("-O.jpg", "-F.jpg") if thumbnail else None

        return Offer(
            name=name,
            price=price,
            store=seller,
            url=url,
            image_url=image_url,
            source="mercadolivre",
        )
    except (KeyError, ValueError, TypeError):
        return None
