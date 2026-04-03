import logging
import os

from aiohttp import web

from db.database import get_deals_by_category

logger = logging.getLogger(__name__)

API_PORT = int(os.getenv("API_PORT", "8080"))
_VALID_CATEGORIES = {"eletronicos", "informatica", "casa"}


async def _handle_products(request: web.Request) -> web.Response:
    category = request.rel_url.query.get("category", "")
    if category not in _VALID_CATEGORIES:
        return web.json_response({"error": "categoria inválida"}, status=400)
    products = get_deals_by_category(category)
    return web.json_response(
        {"products": products, "category": category},
        headers={"Access-Control-Allow-Origin": "*"},
    )


async def _handle_index(_request: web.Request) -> web.FileResponse:
    return web.FileResponse("index.html")


def _create_app() -> web.Application:
    app = web.Application()
    app.router.add_get("/api/products", _handle_products)
    app.router.add_get("/", _handle_index)
    return app


async def start_api() -> web.AppRunner:
    app = _create_app()
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", API_PORT)
    await site.start()
    logger.info(f"API rodando em http://0.0.0.0:{API_PORT}")
    return runner
