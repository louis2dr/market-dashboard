"""Page détail : graphique, indicateurs, actualités et infos d'une valeur."""
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from cache import charger_historique, charger_info, charger_news_ticker, charger_variations
from config import DEFAULT_TICKER, NB_NEWS, PERIODES
from mesure import afficher_outil_mesure
from ui import afficher_news
from univers import nom_du_ticker

ticker = st.session_state.get("ticker", DEFAULT_TICKER)
info = charger_info(ticker)
nom = nom_du_ticker(ticker) or info.get("longName") or info.get("shortName") or ticker
devise = info.get("currency", "")

st.title(nom)
st.caption(" · ".join(x for x in [ticker, info.get("sector"), info.get("industry"), info.get("country")] if x))

# ---------- Chiffres clés ----------
try:
    var = charger_variations([ticker])
except Exception:
    var = None

c1, c2, c3, c4 = st.columns(4)
if var is not None and not var.empty:
    r = var.iloc[0]
    c1.metric("Dernier cours", f"{r['prix']:,.2f} {devise}".strip(), f"{r['variation']:+.2f} %")
if info.get("fiftyTwoWeekHigh"):
    c2.metric("Plus haut 52 sem.", f"{info['fiftyTwoWeekHigh']:,.2f}")
if info.get("fiftyTwoWeekLow"):
    c3.metric("Plus bas 52 sem.", f"{info['fiftyTwoWeekLow']:,.2f}")
if info.get("marketCap"):
    c4.metric("Capitalisation", f"{info['marketCap'] / 1e9:,.1f} Md")

tab_graph, tab_mesure, tab_news, tab_infos = st.tabs(["Graphique", "Mesurer A → B", "Actualités", "À propos"])

# ---------- Graphique ----------
with tab_graph:
    periode = st.radio("Période", list(PERIODES.keys()), index=3, horizontal=True)
    m1, m2 = st.columns(2)
    ma20 = m1.checkbox("Moyenne mobile 20", value=True)
    ma50 = m2.checkbox("Moyenne mobile 50", value=False)

    period, interval = PERIODES[periode]
    try:
        df = charger_historique(ticker, period, interval)
    except Exception as e:
        st.error(f"Erreur lors de la récupération des prix : {e}")
        df = None

    if df is None or df.empty:
        st.warning("Aucune donnée pour ce ticker / cette période.")
    else:
        avec_volume = "Volume" in df and df["Volume"].sum() > 0
        lignes = 2 if avec_volume else 1
        fig = make_subplots(
            rows=lignes, cols=1, shared_xaxes=True, vertical_spacing=0.03,
            row_heights=[0.75, 0.25] if avec_volume else [1.0],
        )
        fig.add_trace(go.Candlestick(
            x=df.index, open=df["Open"], high=df["High"], low=df["Low"], close=df["Close"],
            name="Cours"), row=1, col=1)
        if ma20 and len(df) > 20:
            fig.add_trace(go.Scatter(x=df.index, y=df["Close"].rolling(20).mean(),
                                     name="MM20", line=dict(width=1.5)), row=1, col=1)
        if ma50 and len(df) > 50:
            fig.add_trace(go.Scatter(x=df.index, y=df["Close"].rolling(50).mean(),
                                     name="MM50", line=dict(width=1.5)), row=1, col=1)
        if avec_volume:
            fig.add_trace(go.Bar(x=df.index, y=df["Volume"], name="Volume"), row=2, col=1)
        if not ticker.endswith(("-USD", "=X")):   # on masque les week-ends (hors crypto/devises)
            fig.update_xaxes(rangebreaks=[dict(bounds=["sat", "mon"])])
        fig.update_layout(
            height=650, xaxis_rangeslider_visible=False,
            margin=dict(l=10, r=10, t=10, b=10),
            legend=dict(orientation="h", y=1.02),
        )
        st.plotly_chart(fig)

# ---------- Mesure A → B ----------
with tab_mesure:
    afficher_outil_mesure(ticker)

# ---------- Actualités ----------
with tab_news:
    try:
        with st.spinner("Chargement des actualités…"):
            articles = charger_news_ticker(ticker, NB_NEWS)
    except Exception as e:
        st.error(f"Erreur lors de la récupération des news : {e}")
        articles = []
    afficher_news(articles, colonnes=2)

# ---------- À propos ----------
with tab_infos:
    if not info:
        st.info("Pas d'informations détaillées disponibles pour cette valeur.")
    else:
        if info.get("trailingPE"):
            st.write(f"**PER :** {info['trailingPE']:.1f}")
        if info.get("website"):
            st.write(f"**Site :** {info['website']}")
        if info.get("longBusinessSummary"):
            st.write(info["longBusinessSummary"])

st.caption("À titre informatif uniquement. Ceci n'est pas un conseil financier.")
