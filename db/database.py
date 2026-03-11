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
