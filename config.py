"""Réglages du dashboard : modifiez ce fichier pour personnaliser l'outil."""
from pathlib import Path

DEFAULT_TICKER = "MC.PA"   # valeur affichée au premier lancement

# Libellé -> (période, intervalle des bougies)
PERIODES = {
    "1 jour": ("1d", "5m"),
    "5 jours": ("5d", "30m"),
    "1 mois": ("1mo", "1d"),
    "6 mois": ("6mo", "1d"),
    "1 an": ("1y", "1d"),
    "5 ans": ("5y", "1wk"),
}

CACHE_SECONDES = 300   # les données sont rechargées au plus toutes les 5 min
NB_NEWS = 12           # nombre d'articles affichés

# Fuseau horaire utilisé pour afficher les dates
FUSEAU_HORAIRE = "Europe/Paris"

# ---------- Page d'accueil : actualités générales ----------
NEWS_GENERALES_TICKERS = ["^GSPC", "^FCHI", "^IXIC"]
RSS_FEEDS = [
    ("BBC Business", "https://feeds.bbci.co.uk/news/business/rss.xml"),
    ("Les Echos", "https://services.lesechos.fr/rss/les-echos-finance-marches.xml"),
]

# ---------- Collecte des news (base SQLite) ----------
# Valeurs dont les news sont enregistrées par `python collecte.py`.
# Les valeurs que vous ouvrez dans l'appli ou ajoutées depuis la page « Impact »
# sont collectées automatiquement en plus.
TICKERS_SUIVIS = [
    "^FCHI", "^GSPC", "MC.PA", "TTE.PA", "AIR.PA", "SAN.PA", "BNP.PA",
    "AAPL", "MSFT", "NVDA", "TSLA", "BTC-USD",
]
