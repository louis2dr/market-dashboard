"""Base SQLite : historique des news (titre, lien, date, source, résumé).

Les prix ne sont pas stockés : Yahoo les redonne à tout moment. Ce qui ne se
rattrape pas, c'est l'historique des news, d'où cette base.
"""
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "data" / "market.db"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS news (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker      TEXT NOT NULL,
    titre       TEXT NOT NULL,
    lien        TEXT NOT NULL,
    source      TEXT,
    date_pub    TEXT NOT NULL,      -- ISO 8601, UTC
    resume      TEXT,
    image       TEXT,
    collecte_le TEXT NOT NULL,
    UNIQUE (ticker, lien)
);
CREATE INDEX IF NOT EXISTS idx_news_ticker_date ON news (ticker, date_pub);
"""


def _conn():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.executescript(_SCHEMA)
    return conn


def _iso(dt):
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds")


def enregistrer_news(ticker, articles):
    """Enregistre les articles (doublons ignorés). Retourne le nombre de nouveaux."""
    maintenant = datetime.now(timezone.utc).isoformat(timespec="seconds")
    lignes = [
        (ticker, a["titre"], a["lien"], a.get("source") or "", _iso(a["date"]),
         a.get("resume") or "", a.get("image") or "", maintenant)
        for a in articles if a.get("date") and a.get("lien") and a.get("titre")
    ]
    if not lignes:
        return 0
    with closing(_conn()) as conn, conn:
        avant = conn.total_changes
        conn.executemany(
            "INSERT OR IGNORE INTO news "
            "(ticker, titre, lien, source, date_pub, resume, image, collecte_le) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)", lignes)
        return conn.total_changes - avant


def lire_news(ticker, debut=None, fin=None):
    """News d'une valeur, de la plus récente à la plus ancienne."""
    sql, params = "SELECT * FROM news WHERE ticker = ?", [ticker]
    if debut is not None:
        sql += " AND date_pub >= ?"
        params.append(_iso(debut))
    if fin is not None:
        sql += " AND date_pub <= ?"
        params.append(_iso(fin))
    sql += " ORDER BY date_pub DESC"
    with closing(_conn()) as conn:
        lignes = conn.execute(sql, params).fetchall()
    return [
        {"titre": r["titre"], "lien": r["lien"], "source": r["source"],
         "date": datetime.fromisoformat(r["date_pub"]),
         "resume": r["resume"], "image": r["image"]}
        for r in lignes
    ]


def tickers_avec_news():
    """[(ticker, nombre de news), ...] du plus fourni au moins fourni."""
    with closing(_conn()) as conn:
        lignes = conn.execute(
            "SELECT ticker, COUNT(*) AS n FROM news GROUP BY ticker ORDER BY n DESC, ticker"
        ).fetchall()
    return [(r["ticker"], r["n"]) for r in lignes]


def stats_base():
    with closing(_conn()) as conn:
        r = conn.execute(
            "SELECT COUNT(*) AS total, COUNT(DISTINCT ticker) AS tickers, "
            "MIN(date_pub) AS debut, MAX(date_pub) AS fin FROM news").fetchone()
    return {
        "total": r["total"],
        "tickers": r["tickers"],
        "debut": datetime.fromisoformat(r["debut"]) if r["debut"] else None,
        "fin": datetime.fromisoformat(r["fin"]) if r["fin"] else None,
    }
