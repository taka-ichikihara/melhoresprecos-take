import logging
import random
import re

import httpx
from bs4 import BeautifulSoup

from bot.zoom_scraper import Offer, USER_AGENTS  # Offer compartilhado entre scrapers

logger = logging.getLogger(__name__)

ML_SEARCH_URL = "https://lista.mercadolivre.com.br/{term}"


def search_ml(search_term: str) -> list[Offer]:
    term_slug = search_term.replace(" ", "-")
    url = ML_SEARCH_URL.format(term=term_slug)
    headers = {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "pt-BR,pt;q=0.9",
    }

    try:
        response = httpx.get(url, headers=headers, timeout=10, follow_redirects=True)
        response.raise_for_status()
    except Exception as e:
        logger.error(f"[ML] Erro ao buscar '{search_term}': {e}")
        return []

    return _parse_html(response.text, search_term)


def _parse_html(html: str, search_term: str) -> list[Offer]:
    offers = []
    try:
        soup = BeautifulSoup(html, "lxml")

        items = soup.select("li.ui-search-layout__item")
        for item in items[:10]:
            offer = _parse_item(item)
            if offer:
                offers.append(offer)

    except Exception as e:
        logger.error(f"[ML] Erro ao parsear HTML de '{search_term}': {e}")

    return offers


def _resolve_ml_url(tracking_url: str, headers: dict) -> str:
    """Segue o redirect de tracking do ML e retorna a URL real do produto."""
    try:
        r = httpx.head(tracking_url, headers=headers, timeout=8, follow_redirects=False)
        location = r.headers.get("location", "")
        if location and "mercadolivre.com.br" in location:
            return location.split("?")[0].split("#")[0]
    except Exception:
        pass
    return ""


def _parse_item(item) -> Offer | None:
    try:
        # Nome
        name_el = item.select_one(
            "h2.ui-search-item__title, .poly-component__title, [class*='item__title']"
        )
        if not name_el:
            return None
        name = name_el.get_text(strip=True)

        # Preço — inteiro + centavos separados
        price_int = item.select_one(
            ".andes-money-amount__fraction, [class*='price-tag-fraction']"
        )
        price_dec = item.select_one(
            ".andes-money-amount__cents, [class*='price-tag-cents']"
        )
        if not price_int:
            return None
        price_str = price_int.get_text(strip=True).replace(".", "")
        if price_dec:
            price_str += "." + price_dec.get_text(strip=True)
        price = float(price_str)
        if price <= 0:
            return None

        # Link — resolve o redirect de tracking para URL real do produto
        link_el = item.select_one("a.poly-component__title, a.ui-search-link, a[href*='mercadolivre']")
        if not link_el:
            return None
        tracking_url = link_el.get("href", "")
        headers = {
            "User-Agent": random.choice(USER_AGENTS),
            "Accept-Language": "pt-BR,pt;q=0.9",
        }
        if "click1.mercadolivre" in tracking_url or "mclics" in tracking_url:
            url = _resolve_ml_url(tracking_url, headers)
        else:
            url = tracking_url.split("?")[0].split("#")[0]
        if not url:
            return None

        # Imagem
        img_el = item.select_one("img[src], img[data-src]")
        image_url = None
        if img_el:
            image_url = img_el.get("src") or img_el.get("data-src")
            if image_url and image_url.startswith("data:"):
                image_url = img_el.get("data-src")

        return Offer(
            name=name,
            price=price,
            store="Mercado Livre",
            url=url,
            image_url=image_url,
            source="mercadolivre",
        )
    except (ValueError, AttributeError, TypeError):
        return None
