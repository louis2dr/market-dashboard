"""Annuaire de valeurs (actions, ETF, cryptos, devises) dans une base SQLite locale.

La base `data/univers.db` est remplie par `python importer_univers.py`.
Elle ne contient pas de prix : seulement l'identité des valeurs (ticker, nom,
pays, secteur, place de cotation). Les prix restent récupérés à la demande.
"""
import sqlite3
import unicodedata
from contextlib import closing
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "data" / "univers.db"

TYPES = ["Action", "ETF", "Crypto", "Devise"]

# Places secondaires (cotations croisées, OTC…) : masquées par défaut pour éviter
# de voir la même société 15 fois (Francfort, Stuttgart, Berlin, OTC…).
PLACES_SECONDAIRES = {
    "FRA", "STU", "BER", "MUN", "DUS", "HAM", "HAN",
    "PNK", "MEX", "BUE", "SGO", "IOB", "TLO", "AQS", "BTS", "MCX",
}

# Codes Yahoo des places -> nom lisible (les codes inconnus sont affichés tels quels)
NOMS_BOURSES = {
    "NMS": "Nasdaq", "NGM": "Nasdaq GM", "NCM": "Nasdaq CM", "NYQ": "NYSE",
    "ASE": "NYSE American", "PCX": "NYSE Arca", "BTS": "Cboe BZX",
    "PAR": "Euronext Paris", "AMS": "Euronext Amsterdam", "BRU": "Euronext Bruxelles",
    "GER": "Xetra (Allemagne)", "FRA": "Francfort", "STU": "Stuttgart", "BER": "Berlin",
    "MUN": "Munich", "DUS": "Düsseldorf", "HAM": "Hambourg", "HAN": "Hanovre",
    "LSE": "Londres", "EBS": "SIX Suisse", "MIL": "Milan", "MCE": "Madrid",
    "STO": "Stockholm", "CPH": "Copenhague", "HEL": "Helsinki", "OSL": "Oslo",
    "VIE": "Vienne", "WSE": "Varsovie", "ATH": "Athènes", "IST": "Istanbul",
    "TOR": "Toronto", "VAN": "TSX Venture", "CNQ": "CSE (Canada)",
    "JPX": "Tokyo", "HKG": "Hong Kong", "SHH": "Shanghai", "SHZ": "Shenzhen",
    "TAI": "Taïwan", "TWO": "Taïwan (TPEx)", "KSC": "Corée (KOSPI)", "KOE": "Corée (KOSDAQ)",
    "NSE": "Inde (NSE)", "BSE": "Inde (BSE)", "ASX": "Australie", "SET": "Thaïlande",
    "SES": "Singapour", "KLS": "Malaisie", "JKT": "Indonésie", "SAO": "São Paulo",
    "JNB": "Johannesbourg", "TLV": "Tel Aviv", "SAU": "Arabie saoudite", "CAI": "Le Caire",
    "PNK": "OTC (Pink)", "CCC": "Cryptos", "CCY": "Devises",
}

# Capitalisation -> rang de tri (les plus grosses valeurs d'abord)
TAILLES = {"Mega Cap": 0, "Large Cap": 1, "Mid Cap": 2, "Small Cap": 3, "Micro Cap": 4, "Nano Cap": 5}

COLONNES = ["ticker", "nom", "type", "pays", "secteur", "bourse", "devise",
            "taille", "principal", "rang_place", "ticker_l", "nom_n"]

_SCHEMA = """
CREATE TABLE IF NOT EXISTS instruments (
    ticker    TEXT PRIMARY KEY,
    nom       TEXT NOT NULL,
    type      TEXT NOT NULL,
    pays      TEXT,
    secteur   TEXT,
    bourse    TEXT,
    devise    TEXT,
    taille    INTEGER NOT NULL DEFAULT 9,
    principal INTEGER NOT NULL DEFAULT 1,
    rang_place INTEGER NOT NULL DEFAULT 1,   -- 0 = cotation sur la place d'origine de la société
    ticker_l  TEXT NOT NULL,
    nom_n     TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_instruments_ticker_l ON instruments (ticker_l);
CREATE TABLE IF NOT EXISTS meta (cle TEXT PRIMARY KEY, valeur TEXT);
"""


def normaliser(texte):
    """Minuscules, sans accents, espaces simplifiés (pour la recherche)."""
    texte = unicodedata.normalize("NFKD", str(texte or ""))
    texte = "".join(c for c in texte if not unicodedata.combining(c))
    return " ".join(texte.lower().split())


def _like(texte):
    return texte.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _conn_lecture():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def disponible():
    """True si l'annuaire a été importé."""
    if not DB_PATH.exists():
        return False
    try:
        with closing(_conn_lecture()) as conn:
            return conn.execute("SELECT 1 FROM instruments LIMIT 1").fetchone() is not None
    except sqlite3.Error:
        return False


def version():
    """Date de modification de la base (sert à invalider les caches après un import)."""
    return DB_PATH.stat().st_mtime if DB_PATH.exists() else 0


def infos():
    """{'nb': nombre de valeurs, 'date': date d'import} ou {} si indisponible."""
    if not disponible():
        return {}
    with closing(_conn_lecture()) as conn:
        meta = dict(conn.execute("SELECT cle, valeur FROM meta").fetchall())
    return {"nb": int(meta.get("nb", 0)), "date": meta.get("date_import", "")}


def remplacer(df):
    """Remplace tout le contenu de l'annuaire par le DataFrame (colonnes COLONNES)."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(DB_PATH, timeout=30)) as conn:
        conn.executescript("DROP TABLE IF EXISTS instruments;" + _SCHEMA)
        df[COLONNES].to_sql("instruments", conn, if_exists="append", index=False, chunksize=20000)
        conn.execute("INSERT OR REPLACE INTO meta VALUES ('date_import', ?)",
                     (datetime.now().strftime("%d/%m/%Y"),))
        conn.execute("INSERT OR REPLACE INTO meta VALUES ('nb', ?)", (str(len(df)),))
        conn.commit()


def options(colonne, type_=""):
    """Valeurs possibles d'un filtre : 'pays', 'secteur' ou 'bourse'."""
    if colonne not in ("pays", "secteur", "bourse") or not disponible():
        return []
    sql = f"SELECT {colonne} AS v, COUNT(*) AS n FROM instruments WHERE {colonne} IS NOT NULL AND {colonne} != ''"
    params = []
    if type_:
        sql += " AND type = ?"
        params.append(type_)
    sql += " GROUP BY v ORDER BY " + ("n DESC" if colonne == "bourse" else "v")
    with closing(_conn_lecture()) as conn:
        return [r["v"] for r in conn.execute(sql, params).fetchall()]


def obtenir(ticker):
    """Fiche d'une valeur (dict) ou None."""
    if not DB_PATH.exists():
        return None
    try:
        with closing(_conn_lecture()) as conn:
            r = conn.execute("SELECT * FROM instruments WHERE ticker = ?", (ticker,)).fetchone()
    except sqlite3.Error:
        return None
    return dict(r) if r else None


def chercher(texte="", type_="", pays="", bourse="", secteur="", secondaires=False, limite=50):
    """Recherche dans l'annuaire. Retourne (liste de dict, nombre total de résultats)."""
    if not disponible():
        return [], 0
    q = normaliser(texte)
    cond, params = [], []
    for colonne, valeur in (("type", type_), ("pays", pays), ("bourse", bourse), ("secteur", secteur)):
        if valeur:
            cond.append(f"{colonne} = ?")
            params.append(valeur)
    if not secondaires:
        cond.append("principal = 1")

    ordre, ordre_params = "rang_place, taille, nom", []
    if q:
        motif = _like(q)
        cond.append("(nom_n LIKE ? ESCAPE '\\' OR ticker_l LIKE ? ESCAPE '\\')")
        params += [f"%{motif}%", f"%{motif}%"]
        # 0 : ticker exact · 1 : nom commençant par la saisie · 2 : ticker commençant par · 3 : le reste
        ordre = ("CASE WHEN ticker_l = ? THEN 0 WHEN nom_n LIKE ? ESCAPE '\\' THEN 1 "
                 "WHEN ticker_l LIKE ? ESCAPE '\\' THEN 2 ELSE 3 END, rang_place, taille, LENGTH(nom), nom")
        ordre_params = [q, f"{motif}%", f"{motif}%"]

    where = " AND ".join(cond) or "1 = 1"
    with closing(_conn_lecture()) as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM instruments WHERE {where}", params).fetchone()[0]
        lignes = conn.execute(
            f"SELECT ticker, nom, type, pays, secteur, bourse, devise FROM instruments "
            f"WHERE {where} ORDER BY {ordre} LIMIT ?", params + ordre_params + [limite]).fetchall()
    return [dict(r) for r in lignes], total
