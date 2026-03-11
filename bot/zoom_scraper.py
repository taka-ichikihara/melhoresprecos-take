import logging
import random
import re

import httpx
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) Gecko/20100101 Firefox/125.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_4) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Safari/605.1.15",
]

BASE_URL = "https://www.zoom.com.br/search"
ZOOM_ORIGIN = "https://www.zoom.com.br"


class Offer:
    __slots__ = ("name", "price", "store", "url", "image_url", "source")

    def __init__(
        self,
        name: str,
        price: float,
        store: str,
        url: str,
        image_url: str | None,
        source: str,
    ) -> None:
        self.name = name
        self.price = price
        self.store = store
        self.url = url
        self.image_url = image_url
        self.source = source

    def __repr__(self) -> str:
        return f"Offer(name={self.name!r}, price={self.price}, store={self.store!r}, source={self.source!r})"


def search_zoom(search_term: str) -> list[Offer]:
    headers = {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "pt-BR,pt;q=0.9",
    }
    params = {"q": search_term}

    try:
        response = httpx.get(
            BASE_URL, params=params, headers=headers, timeout=10, follow_redirects=True
        )
        response.raise_for_status()
    except Exception as e:
        logger.error(f"[Zoom] Erro ao buscar '{search_term}': {e}")
        return []

    return _parse_results(response.text)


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
        logger.error(f"[Zoom] Erro ao parsear HTML: {e}")

    return offers


def _parse_card(card) -> "Offer | None":
    try:
        # Nome
        name_el = card.select_one("[class*=Title], [class*=title], [class*=Name], h3")
        if not name_el:
            return None
        name = name_el.get_text(strip=True)

        # Preço — formato "R$ 3.999,99"
        price_el = card.select_one("[class*=Price], [class*=price]")
        if not price_el:
            return None
        price_text = re.sub(r"[^\d,]", "", price_el.get_text(strip=True))
        price = float(price_text.replace(",", "."))
        if price <= 0:
            return None

        # Link relativo → absoluto
        link_el = card.select_one("a[href]")
        if not link_el:
            return None
        href = link_el.get("href", "")
        url = href if href.startswith("http") else ZOOM_ORIGIN + href

        # Loja (Via X)
        store_el = card.select_one("[class*=Store], [class*=store], [class*=Merchant]")
        store = store_el.get_text(strip=True) if store_el else "Zoom"
        # Limpar prefixo "Via "
        store = store.removeprefix("Via ").strip()

        # Imagem
        img_el = card.select_one("img[src]")
        image_url = img_el.get("src") if img_el else None

        return Offer(
            name=name,
            price=price,
            store=store,
            url=url,
            image_url=image_url,
            source="zoom",
        )
    except (ValueError, AttributeError, TypeError):
        return None
