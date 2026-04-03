import hashlib
import os
import sqlite3
from datetime import datetime, timezone

from config import DB_PATH


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init() -> None:
    """Cria as tabelas se não existirem. Chamado no startup."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

    conn = get_connection()
    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS products (
                id           TEXT PRIMARY KEY,
                name         TEXT NOT NULL,
                source       TEXT NOT NULL,
                url          TEXT NOT NULL,
                last_price   REAL,
                last_checked TEXT
            );

            CREATE TABLE IF NOT EXISTS price_history (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id TEXT NOT NULL,
                price      REAL NOT NULL,
                store      TEXT,
                source     TEXT,
                checked_at TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS sent_alerts (
                offer_id TEXT PRIMARY KEY,
                sent_at  TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS product_descriptions (
                product_name TEXT PRIMARY KEY,
                description  TEXT NOT NULL,
                created_at   TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS monitored_products (
                id          TEXT PRIMARY KEY,
                name        TEXT NOT NULL,
                search_term TEXT NOT NULL,
                source      TEXT DEFAULT 'seed',
                added_at    TEXT DEFAULT (datetime('now')),
                active      INTEGER DEFAULT 1
            );
        """)
    finally:
        conn.close()


def generate_offer_id(url: str) -> str:
    return hashlib.md5(url.encode()).hexdigest()


def get_last_price(offer_id: str) -> float | None:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT last_price FROM products WHERE id = ?", (offer_id,)
        ).fetchone()
        return float(row["last_price"]) if row and row["last_price"] is not None else None
    finally:
        conn.close()


def save_price(
    offer_id: str,
    price: float,
    name: str,
    url: str,
    store: str,
    source: str,
) -> None:
    now = datetime.now(timezone.utc).isoformat()
    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO products (id, name, source, url, last_price, last_checked)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                last_price   = excluded.last_price,
                last_checked = excluded.last_checked
            """,
            (offer_id, name, source, url, price, now),
        )
        conn.execute(
            "INSERT INTO price_history (product_id, price, store, source) VALUES (?, ?, ?, ?)",
            (offer_id, price, store, source),
        )
        conn.commit()
    finally:
        conn.close()


def was_alert_sent(offer_id: str) -> bool:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT 1 FROM sent_alerts WHERE offer_id = ?", (offer_id,)
        ).fetchone()
        return row is not None
    finally:
        conn.close()


def mark_alert_sent(offer_id: str) -> None:
    conn = get_connection()
    try:
        conn.execute(
            "INSERT OR REPLACE INTO sent_alerts (offer_id) VALUES (?)", (offer_id,)
        )
        conn.commit()
    finally:
        conn.close()


def clear_alert(offer_id: str) -> None:
    """Remove o registro de alerta enviado (quando preço sobe ou se mantém)."""
    conn = get_connection()
    try:
        conn.execute("DELETE FROM sent_alerts WHERE offer_id = ?", (offer_id,))
        conn.commit()
    finally:
        conn.close()


def get_product_description(product_name: str) -> str | None:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT description FROM product_descriptions WHERE product_name = ?",
            (product_name,),
        ).fetchone()
        return str(row["description"]) if row else None
    finally:
        conn.close()


def save_product_description(product_name: str, description: str) -> None:
    conn = get_connection()
    try:
        conn.execute(
            "INSERT OR REPLACE INTO product_descriptions (product_name, description) VALUES (?, ?)",
            (product_name, description),
        )
        conn.commit()
    finally:
        conn.close()


# ─── Monitored Products (lista dinâmica) ──────────────────────────────────────

def seed_monitored_products(products: list) -> None:
    """Insere os produtos seed (hardcoded) se não existirem."""
    conn = get_connection()
    try:
        for p in products:
            pid = hashlib.md5(p["search_term"].encode()).hexdigest()
            conn.execute(
                "INSERT OR IGNORE INTO monitored_products (id, name, search_term, source) VALUES (?, ?, ?, 'seed')",
                (pid, p["name"], p["search_term"]),
            )
        conn.commit()
    finally:
        conn.close()


def get_monitored_products() -> list:
    """Retorna todos os produtos ativos para monitorar."""
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT name, search_term FROM monitored_products WHERE active = 1"
        ).fetchall()
        return [{"name": row["name"], "search_term": row["search_term"]} for row in rows]
    finally:
        conn.close()


def add_monitored_product(name: str, search_term: str, source: str = "discovery") -> bool:
    """Adiciona produto ao monitoramento. Retorna True se foi inserido."""
    pid = hashlib.md5(search_term.encode()).hexdigest()
    conn = get_connection()
    try:
        cursor = conn.execute(
            "INSERT OR IGNORE INTO monitored_products (id, name, search_term, source) VALUES (?, ?, ?, ?)",
            (pid, name, search_term, source),
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def count_monitored_products() -> int:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT COUNT(*) as c FROM monitored_products WHERE active = 1"
        ).fetchone()
        return int(row["c"])
    finally:
        conn.close()


_CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "eletronicos": [
        "smartphone", "iphone", "celular", "samsung galaxy", "motorola",
        "smart tv", "televisor", "tablet", "ipad",
        "fone", "headphone", "earbuds", "airpods", "soundbar", "caixa de som",
        "playstation", "xbox", "nintendo", "console", "videogame",
        "camera", "mirrorless", "gopro", "drone", "dji",
        "smartwatch", "apple watch", "galaxy watch",
    ],
    "informatica": [
        "notebook", "laptop", "ultrabook",
        "teclado", "mouse", "mousepad",
        "monitor", "headset gamer",
        "placa de video", "gpu", "rtx", " rx ",
        "processador", "ryzen", "intel core",
        "ssd", "nvme", "hd externo", "pen drive",
        "memoria ram", "ddr4", "ddr5",
        "fonte atx", "gabinete", "cooler",
        "roteador", "wi-fi", "wifi",
        "impressora",
    ],
    "casa": [
        "aspirador", "robô", "robo",
        "ar condicionado", "split", "inverter",
        "geladeira", "refrigerador",
        "fogão", "fogao", "cooktop",
        "micro-ondas", "microondas",
        "lavadora", "maquina de lavar",
        "secadora",
        "liquidificador", "batedeira", "cafeteira",
        "ventilador", "climatizador",
        "purificador",
    ],
}


def get_deals_by_category(category: str, limit: int = 12) -> list[dict]:
    """Retorna produtos com queda de preço filtrados por categoria.
    Se não houver quedas, retorna os produtos mais recentes da categoria."""
    if category not in _CATEGORY_KEYWORDS:
        return []
    keywords = _CATEGORY_KEYWORDS[category]
    conn = get_connection()
    try:
        rows = conn.execute("""
            SELECT p.id, p.name, p.url, p.last_price,
                   MAX(ph.price) AS max_price,
                   (SELECT ph2.store FROM price_history ph2
                    WHERE ph2.product_id = p.id
                    ORDER BY ph2.checked_at DESC LIMIT 1) AS store
            FROM products p
            JOIN price_history ph ON ph.product_id = p.id
            WHERE p.last_price IS NOT NULL AND p.last_price > 0
            GROUP BY p.id
            HAVING p.last_price < MAX(ph.price)
            ORDER BY (MAX(ph.price) - p.last_price) / MAX(ph.price) DESC
            LIMIT 300
        """).fetchall()

        result = _filter_by_keywords(rows, keywords, limit, with_discount=True)

        if not result:
            fallback = conn.execute("""
                SELECT p.id, p.name, p.url, p.last_price,
                       NULL AS max_price,
                       (SELECT ph2.store FROM price_history ph2
                        WHERE ph2.product_id = p.id
                        ORDER BY ph2.checked_at DESC LIMIT 1) AS store
                FROM products p
                WHERE p.last_price IS NOT NULL AND p.last_price > 0
                ORDER BY p.last_checked DESC
                LIMIT 300
            """).fetchall()
            result = _filter_by_keywords(fallback, keywords, limit, with_discount=False)

        return result
    finally:
        conn.close()


def _filter_by_keywords(
    rows: list,
    keywords: list[str],
    limit: int,
    with_discount: bool,
) -> list[dict]:
    result = []
    for row in rows:
        name_lower = row["name"].lower()
        if any(kw in name_lower for kw in keywords):
            item: dict = {
                "name": row["name"],
                "price": row["last_price"],
                "store": row["store"] or "Ver loja",
                "url": row["url"],
            }
            if with_discount and row["max_price"] and row["max_price"] > row["last_price"]:
                item["old_price"] = row["max_price"]
                item["discount"] = round(
                    (1 - row["last_price"] / row["max_price"]) * 100
                )
            else:
                item["old_price"] = None
                item["discount"] = None
            result.append(item)
            if len(result) >= limit:
                break
    return result


def get_monitored_search_terms() -> set:
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT search_term FROM monitored_products WHERE active = 1"
        ).fetchall()
        return {row["search_term"] for row in rows}
    finally:
        conn.close()
