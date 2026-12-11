"""Fonctions de chargement avec cache Streamlit (évite de re-télécharger à chaque clic)."""
import streamlit as st

import db
from config import CACHE_SECONDES, NEWS_GENERALES_TICKERS, RSS_FEEDS
from sources import news, prix


@st.cache_data(ttl=CACHE_SECONDES, show_spinner=False)
def charger_historique(ticker, period, interval):
    return prix.get_historique(ticker, period, interval)


@st.cache_data(ttl=CACHE_SECONDES, show_spinner=False)
def charger_variations(tickers):
    return prix.get_variations(tickers)


@st.cache_data(ttl=3600, show_spinner=False)
def charger_info(ticker):
    return prix.get_info(ticker)


@st.cache_data(ttl=CACHE_SECONDES, show_spinner=False)
def charger_news_ticker(ticker, limite):
    articles = news.get_news_ticker(ticker, limite)
    try:
        db.enregistrer_news(ticker, articles)   # on garde l'historique des news
    except Exception:
        pass                                    # la base ne doit jamais bloquer l'affichage
    return articles


@st.cache_data(ttl=CACHE_SECONDES, show_spinner=False)
def charger_news_generale(limite):
    return news.get_news_generale(limite, NEWS_GENERALES_TICKERS, RSS_FEEDS)
