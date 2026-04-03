import logging
import random
import re

import httpx
from bs4 import BeautifulSoup

from bot.zoom_scraper import Offer, USER_AGENTS

logger = logging.getLogger(__name__)

BASE_URL = "https://www.buscape.com.br/search"
BUSCAPE_ORIGIN = "https://www.buscape.com.br"


def search_ml(search_term: str) -> list[Offer]:
    """Busca no Buscapé (substituto do ML — agrega Amazon, Magalu, KaBuM, etc.)."""
    headers = {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "pt-BR,pt;q=0.9",
    }
    params = {"q": search_term}

    try:
        response = httpx.get(
            BASE_URL, params=params, headers=headers, timeout=12, follow_redirects=True
        )
        response.raise_for_status()
    except Exception as e:
        logger.error(f"[Buscape] Erro ao buscar '{search_term}': {e}")
        return []

    return _parse_results(response.text)


def _parse_price(text: str) -> float | None:
    text = text.strip()
    m = re.search(r"(\d{1,3}(?:\.\d{3})*),(\d{2})", text)
    if m:
        return float(m.group(1).replace(".", "") + "." + m.group(2))
    m = re.search(r"\d+", text)
    if m:
        return float(m.group(0))
    return None


def _parse_results(html: str) -> list[Offer]:
    offers = []
    try:
        soup = BeautifulSoup(html, "lxml")
        cards = soup.select("[class*=Root_OrqProductCard]")

        for card in cards[:10]:
            offer = _parse_card(card)
            if offer:
                offers.append(offer)
    except Exception as e:
        logger.error(f"[Buscape] Erro ao parsear HTML: {e}")
    return offers


def _parse_card(card) -> "Offer | None":
    try:
        name_el = card.select_one("[class*=Name_OrqProductCard], [class*=Title], h3")
        if not name_el:
            return None
        name = name_el.get_text(strip=True)
        if not name:
            return None

        price_el = (
            card.select_one("[class*=priceSales], [class*=priceValue]")
            or card.select_one("[class*=Price], [class*=price]")
        )
        if not price_el:
            return None
        price = _parse_price(price_el.get_text(strip=True))
        if not price or price <= 0:
            return None

        link_el = card.select_one("a[href]")
        if not link_el:
            return None
        href = link_el.get("href", "")
        url = href if href.startswith("http") else BUSCAPE_ORIGIN + href

        store_el = card.select_one("[class*=Store], [class*=store], [class*=Merchant]")
        store = store_el.get_text(strip=True) if store_el else "Buscapé"
        store = store.removeprefix("Via ").strip()

        img_el = card.select_one("img[src]")
        image_url = img_el.get("src") if img_el else None

        return Offer(
            name=name,
            price=price,
            store=store,
            url=url,
            image_url=image_url,
            source="buscape",
        )
    except (ValueError, AttributeError, TypeError):
        return None
