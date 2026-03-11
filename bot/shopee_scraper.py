import logging
import re

from bot.zoom_scraper import Offer

logger = logging.getLogger(__name__)

_browser = None
_pw = None


async def init_browser() -> None:
    global _browser, _pw
    if _browser is not None:
        return
    try:
        from playwright.async_api import async_playwright
        _pw = await async_playwright().start()
        _browser = await _pw.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"],
        )
        logger.info("[Shopee] Browser Playwright iniciado")
    except Exception as e:
        logger.error(f"[Shopee] Falha ao iniciar browser: {e}")
        _browser = None


async def close_browser() -> None:
    global _browser, _pw
    if _browser:
        await _browser.close()
        _browser = None
    if _pw:
        await _pw.stop()
        _pw = None


async def search_shopee(search_term: str) -> list[Offer]:
    if _browser is None:
        logger.warning("[Shopee] Browser não inicializado - pulando")
        return []

    context = await _browser.new_context(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
        locale="pt-BR",
        viewport={"width": 1280, "height": 800},
    )
    page = await context.new_page()

    try:
        url = f"https://shopee.com.br/search?keyword={search_term.replace(' ', '%20')}"
        await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        # Aguarda produtos carregarem
        await page.wait_for_timeout(4000)

        products = await page.evaluate("""() => {
            const results = [];
            // Seletor principal dos cards de produto
            const cards = document.querySelectorAll('li[data-sqe="item"], .col-xs-2-4, [class*="shopee-search-item-result__item"]');
            cards.forEach(card => {
                const link = card.querySelector('a[href*="/shopee.com.br/"], a[href*="-i."]');
                const nameEl = card.querySelector('[class*="ellipsis"], [class*="name"], [data-sqe="name"]');
                const priceEl = card.querySelector('[class*="price"], [data-sqe="price"]');

                if (!link || !nameEl) return;

                const name = nameEl.innerText?.trim();
                const priceText = priceEl?.innerText?.trim() || '';
                const href = link.href;

                if (name && href && href.includes('.com.br')) {
                    results.push({ name, priceText, url: href });
                }
            });
            return results.slice(0, 10);
        }""")

        offers = []
        for p in products:
            price = _parse_price(p.get("priceText", ""))
            if price <= 0:
                continue
            name = p.get("name", "").strip()
            url = p.get("url", "").split("?")[0]
            if not name or not url:
                continue
            offers.append(Offer(
                name=name,
                price=price,
                store="Shopee",
                url=url,
                image_url=None,
                source="shopee",
            ))

        logger.info(f"[Shopee] '{search_term}': {len(offers)} ofertas")
        return offers

    except Exception as e:
        logger.error(f"[Shopee] Erro em '{search_term}': {e}")
        return []
    finally:
        await context.close()


def _parse_price(text: str) -> float:
    """Extrai preço de strings como 'R$ 1.234,56' ou '1234.56'."""
    nums = re.findall(r"[\d.,]+", text)
    for n in nums:
        try:
            clean = n.replace(".", "").replace(",", ".")
            val = float(clean)
            if val > 0:
                return val
        except ValueError:
            continue
    return 0.0
