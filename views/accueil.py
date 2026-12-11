"""Page d'accueil : infos importantes de la journée."""
from datetime import date

import streamlit as st

from cache import charger_news_generale, charger_variations
from config import NB_NEWS
from ui import afficher_news, ouvrir_ticker
from univers import UNIVERS, nom_du_ticker, tickers_palmares

st.title("Résumé des marchés")
st.caption(f"{date.today():%d/%m/%Y} · données différées (~15 min) · mises à jour toutes les 5 min")

# ---------- Grands indices ----------
st.subheader("Grands indices")
indices = UNIVERS["Indices"]
try:
    with st.spinner("Chargement des indices…"):
        var_idx = charger_variations(list(indices.values())).set_index("ticker")
except Exception as e:
    st.error(f"Impossible de charger les indices : {e}")
    var_idx = None

if var_idx is not None and not var_idx.empty:
    cols = st.columns(4)
    for i, (nom, t) in enumerate(indices.items()):
        if t in var_idx.index:
            r = var_idx.loc[t]
            cols[i % 4].metric(nom, f"{r['prix']:,.2f}", f"{r['variation']:+.2f} %")

# ---------- Palmarès ----------
st.subheader("Plus fortes hausses et baisses")
st.caption("Dernière séance disponible vs séance précédente, parmi les valeurs de la liste. "
           "Cliquez sur une valeur pour ouvrir sa page détail.")
try:
    with st.spinner("Calcul du palmarès…"):
        var = charger_variations(tickers_palmares())
except Exception as e:
    st.error(f"Impossible de calculer le palmarès : {e}")
    var = None

if var is not None and not var.empty:
    col_h, col_b = st.columns(2)
    with col_h:
        st.markdown("**Hausses**")
        for r in var.nlargest(5, "variation").itertuples():
            if st.button(f"{nom_du_ticker(r.ticker) or r.ticker} ({r.ticker})   {r.variation:+.2f} %",
                         key=f"hausse_{r.ticker}"):
                ouvrir_ticker(r.ticker)
    with col_b:
        st.markdown("**Baisses**")
        for r in var.nsmallest(5, "variation").itertuples():
            if st.button(f"{nom_du_ticker(r.ticker) or r.ticker} ({r.ticker})   {r.variation:+.2f} %",
                         key=f"baisse_{r.ticker}"):
                ouvrir_ticker(r.ticker)

# ---------- Actualités ----------
st.subheader("À la une")
try:
    with st.spinner("Chargement des actualités…"):
        articles = charger_news_generale(NB_NEWS)
except Exception as e:
    st.error(f"Impossible de charger les actualités : {e}")
    articles = []
afficher_news(articles, colonnes=3)

st.caption("À titre informatif uniquement. Ceci n'est pas un conseil financier.")
