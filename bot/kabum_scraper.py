import json
import logging
import random
import re

import httpx

from bot.zoom_scraper import Offer, USER_AGENTS

logger = logging.getLogger(__name__)

KABUM_SEARCH_URL = "https://www.kabum.com.br/busca/{term}"


def search_kabum(search_term: str) -> list[Offer]:
    term_slug = search_term.replace(" ", "-")
    url = KABUM_SEARCH_URL.format(term=term_slug)
    headers = {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml",
        "Accept-Language": "pt-BR,pt;q=0.9",
    }

    try:
        resp = httpx.get(url, headers=headers, timeout=12, follow_redirects=True)
        resp.raise_for_status()
    except Exception as e:
        logger.error(f"[Kabum] Erro ao buscar '{search_term}': {e}")
        return []

    return _parse_next_data(resp.text, search_term)


def _parse_next_data(html: str, search_term: str) -> list[Offer]:
    offers = []
    try:
        match = re.search(
            r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>',
            html,
            re.DOTALL,
        )
        if not match:
            logger.warning(f"[Kabum] __NEXT_DATA__ não encontrado para '{search_term}'")
            return []

        data = json.loads(match.group(1))
        products = data["props"]["pageProps"]["data"]["catalogServer"]["data"]

        for p in products[:10]:
            try:
                name = p.get("name", "").strip()
                if not name:
                    continue

                # Preferência: preço com desconto > preço normal > preço "de"
                price_raw = (
                    p.get("priceWithDiscount")
                    or p.get("price")
                    or p.get("priceFrom")
                )
                if not price_raw:
                    continue
                # Se já é número (float/int da API JSON), usa direto
                # Se for string BR ("1.299,99"), converte separadores
                if isinstance(price_raw, (int, float)):
                    price = float(price_raw)
                else:
                    price_str = str(price_raw).replace(".", "").replace(",", ".")
                    price = float(price_str)
                if price <= 0:
                    continue

                code = p.get("code", "")
                friendly = p.get("friendlyName", "")
                product_url = f"https://www.kabum.com.br/produto/{code}/{friendly}"

                image_url = p.get("image") or None

                offers.append(Offer(
                    name=name,
                    price=price,
                    store=p.get("sellerName", "KaBuM!"),
                    url=product_url,
                    image_url=image_url,
                    source="kabum",
                ))
            except (ValueError, TypeError, KeyError):
                continue

    except Exception as e:
        logger.error(f"[Kabum] Erro ao parsear dados de '{search_term}': {e}")

    return offers
