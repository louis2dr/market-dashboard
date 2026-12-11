"""Collecte les news des valeurs suivies et les enregistre en base.

Une fois :            python collecte.py
En continu (30 min) : python collecte.py --boucle 30
"""
import argparse
import time
from datetime import datetime

import db
from config import TICKERS_SUIVIS
from sources.news import get_news_ticker


def tickers_a_collecter():
    """Valeurs du config + toutes celles déjà présentes en base."""
    return list(dict.fromkeys(TICKERS_SUIVIS + [t for t, _ in db.tickers_avec_news()]))


def collecter(tickers):
    """Récupère et enregistre les news. Retourne le nombre de nouvelles news."""
    total = 0
    for t in tickers:
        try:
            total += db.enregistrer_news(t, get_news_ticker(t, 50))
        except Exception as e:
            print(f"  {t} : erreur ({e})")
    return total


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Collecte des news financières")
    parser.add_argument("--boucle", type=int, metavar="MINUTES",
                        help="relancer la collecte toutes les N minutes")
    args = parser.parse_args()

    while True:
        liste = tickers_a_collecter()
        n = collecter(liste)
        print(f"[{datetime.now():%d/%m %H:%M}] {n} nouvelle(s) news ({len(liste)} valeurs)", flush=True)
        if not args.boucle:
            break
        time.sleep(args.boucle * 60)
