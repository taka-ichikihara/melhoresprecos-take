import logging
import random
import time

import httpx
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

# Categorias de eletrônicos para descoberta automática de produtos
DISCOVERY_TERMS = [
    # Smartphones
    "smartphone samsung galaxy",
    "smartphone motorola edge",
    "iphone apple",
    # Notebooks
    "notebook gamer rtx",
    "notebook dell inspiron",
    "notebook lenovo ideapad",
    # TVs
    "smart tv samsung 50 polegadas",
    "smart tv lg 55 polegadas",
    # Tablets
    "tablet samsung galaxy tab",
    "ipad apple",
    # Periféricos gamer
    "teclado mecanico gamer",
    "mouse gamer rgb",
    "monitor gamer 144hz",
    "headset gamer usb",
    # Hardware PC
    "placa de video nvidia rtx",
    "processador ryzen amd",
    "ssd nvme m2",
    "memoria ram ddr4",
    "fonte atx modular",
    "gabinete gamer",
    # Áudio
    "fone bluetooth anc",
    "caixa de som bluetooth jbl",
    "soundbar samsung",
    # Consoles e jogos
    "playstation 5",
    "xbox series x",
    "nintendo switch oled",
    # Câmeras
    "camera mirrorless sony",
    "gopro action camera",
    "drone dji mini",
    # Wearables
    "smartwatch samsung galaxy watch",
    "apple watch",
    # Redes
    "roteador wifi 6",
    "switch gerenciavel",
    # Armazenamento externo
    "hd externo 2tb",
    "pen drive 128gb",
    # Impressoras
    "impressora multifuncional",
    # Eletroportáteis / casa
    "aspirador robo",
    "ar condicionado split inverter",
]

_USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:124.0) Gecko/20100101 Firefox/124.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
]

MAX_PRODUCTS = 200  # Limite total de produtos monitorados


def _search_zoom(term: str) -> list:
    """Busca no Zoom e retorna até 3 produtos encontrados."""
    url = f"https://www.zoom.com.br/search?q={term.replace(' ', '+')}"
    headers = {
        "User-Agent": random.choice(_USER_AGENTS),
        "Accept-Language": "pt-BR,pt;q=0.9",
    }
    try:
        with httpx.Client(timeout=15, follow_redirects=True) as client:
            resp = client.get(url, headers=headers)
            resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "lxml")
        cards = soup.select("[class*=Root_OrqProductCard]")[:5]
        products = []
        for card in cards:
            title_el = card.select_one("[class*=Title]")
            if title_el:
                name = title_el.get_text(strip=True)
                if len(name) > 10:
                    products.append({
                        "name": name[:100],
                        "search_term": name[:60],
                        "source": "discovery",
                    })
        return products
    except Exception as e:
        logger.debug(f"[Discovery] Zoom erro '{term}': {e}")
        return []


def discover_new_products() -> list:
    """
    Percorre DISCOVERY_TERMS, busca produtos no Zoom e retorna
    apenas os que ainda não estão sendo monitorados.
    """
    from db.database import count_monitored_products, get_monitored_search_terms

    current_count = count_monitored_products()
    if current_count >= MAX_PRODUCTS:
        logger.info(f"[Discovery] Limite atingido ({current_count}/{MAX_PRODUCTS}) - pulando")
        return []

    slots = MAX_PRODUCTS - current_count
    existing = get_monitored_search_terms()

    terms = random.sample(DISCOVERY_TERMS, len(DISCOVERY_TERMS))
    new_products = []

    for term in terms:
        if len(new_products) >= slots:
            break
        found = _search_zoom(term)
        for p in found:
            key = p["search_term"].lower()[:50]
            if not any(key in ex.lower() for ex in existing):
                new_products.append(p)
                existing.add(p["search_term"])
        time.sleep(random.uniform(2.0, 4.0))  # Anti-bloqueio

    logger.info(f"[Discovery] {len(new_products)} novos produtos descobertos")
    return new_products
