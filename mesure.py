"""Outil « Mesurer A → B » : variation du cours entre deux points choisis."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import db
from analyse.mesure import mesurer
from cache import charger_historique
from config import PERIODES


def _fmt(ts, intraday):
    return ts.strftime("%d/%m/%Y %H:%M") if intraday else ts.strftime("%d/%m/%Y")


def _indices_selectionnes(cle, n):
    """Positions des points sélectionnés sur le graphique (état de la sélection)."""
    etat = st.session_state.get(cle)
    try:
        points = etat["selection"]["points"]
    except (KeyError, TypeError):
        return []
    idx = set()
    for p in points:
        if p.get("curve_number", 0) != 0:
            continue
        i = p.get("point_index", p.get("point_number"))
        if isinstance(i, int) and 0 <= i < n:
            idx.add(i)
    return sorted(idx)


def _en_utc(ts):
    ts = pd.Timestamp(ts)
    ts = ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")
    return ts.to_pydatetime()


def afficher_outil_mesure(ticker):
    st.caption(
        "Choisissez deux points : soit avec le curseur ci-dessous, soit directement sur le graphique "
        "(sélectionnez une zone avec l'outil de sélection de la barre du graphique, ou cliquez sur "
        "plusieurs points avec Maj). Double-clic sur le graphique pour effacer la sélection."
    )
    periode = st.radio("Période", list(PERIODES.keys()), index=3, horizontal=True, key="mesure_periode")
    period, interval = PERIODES[periode]
    intraday = interval not in ("1d", "1wk")

    try:
        df = charger_historique(ticker, period, interval)
    except Exception as e:
        st.error(f"Erreur lors de la récupération des prix : {e}")
        return
    if df is None or df.empty or "Close" not in df:
        st.warning("Aucune donnée pour cette période.")
        return
    closes = df["Close"].dropna()
    n = len(closes)
    if n < 2:
        st.warning("Pas assez de points pour mesurer une variation.")
        return

    cle_graph = f"mesure_chart_{ticker}_{periode}"
    selection = _indices_selectionnes(cle_graph, n)

    i0, i1 = st.select_slider(
        "Point A  →  Point B",
        options=list(range(n)),
        value=(0, n - 1),
        format_func=lambda i: _fmt(closes.index[i], intraday),
        key=f"mesure_slider_{ticker}_{periode}",
    )
    if len(selection) >= 2:
        a, b = selection[0], selection[-1]
        st.info("Points pris depuis la sélection sur le graphique (double-clic pour revenir au curseur).")
    else:
        a, b = i0, i1

    r = mesurer(closes, a, b)

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=closes.index, y=closes.values, mode="lines+markers",
                             name="Clôture", line=dict(width=1.5), marker=dict(size=5)))
    fig.add_trace(go.Scatter(
        x=[r["debut"], r["fin"]], y=[r["prix_a"], r["prix_b"]],
        mode="markers+text", text=["A", "B"], textposition="top center",
        marker=dict(size=13, color=["#2ca02c", "#d62728"], line=dict(width=1)),
        hoverinfo="skip", showlegend=False))
    fig.update_layout(height=450, showlegend=False, margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig, key=cle_graph, on_select="rerun", selection_mode=("points", "box"))

    # ---------- Résultat ----------
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Point A", f"{r['prix_a']:,.2f}", _fmt(r["debut"], intraday), delta_color="off")
    c2.metric("Point B", f"{r['prix_b']:,.2f}", _fmt(r["fin"], intraday), delta_color="off")
    c3.metric("Variation A → B", f"{r['variation_pct']:+.2f} %", f"{r['variation_abs']:+,.2f}")
    c4.metric("Nombre de points", r["nb_points"])

    seuil = st.number_input("Seuil x (%)", min_value=0.0, value=5.0, step=0.5, key="mesure_seuil")
    v = r["variation_pct"]
    if abs(v) >= seuil:
        sens = "monté" if v > 0 else "baissé"
        st.success(f"Oui : entre A et B, le cours a {sens} de {abs(v):.2f} %, soit au moins {seuil:g} %.")
    else:
        st.info(f"Non : la variation entre A et B est de {v:+.2f} %, sous le seuil de {seuil:g} %.")

    st.caption(
        f"Entre A et B : plus haut {r['plus_haut']:,.2f} · plus bas {r['plus_bas']:,.2f} · "
        f"repli maximal depuis un sommet {r['baisse_max_pct']:.2f} %."
    )

    # ---------- News publiées entre A et B (si déjà enregistrées) ----------
    fin = _en_utc(r["fin"]) + (pd.Timedelta(days=1) if not intraday else pd.Timedelta(0))
    entre = db.lire_news(ticker, _en_utc(r["debut"]), fin)
    with st.expander(f"News enregistrées entre A et B ({len(entre)})"):
        if not entre:
            st.caption("Aucune news enregistrée sur cette période. La base se remplit au fil du temps "
                       "(voir la page « Impact des news »).")
        for art in entre[:20]:
            st.markdown(f"- {art['date']:%d/%m/%Y %H:%M} · [{art['titre']}]({art['lien']})")
