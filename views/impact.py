"""Page « Impact des news » : les news ont-elles fait bouger le cours ?"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import db
from analyse.impact import calculer_impacts, comparer_jours, stats_par_horizon
from cache import charger_historique
from collecte import collecter, tickers_a_collecter
from univers import nom_du_ticker

st.title("Impact des news sur le cours")
st.caption("Pour chaque news enregistrée, on regarde ce que le cours a fait ensuite, "
           "et on le compare à un mouvement ordinaire de la valeur.")

with st.expander("Comment l'impact est-il mesuré ?"):
    st.markdown(
        "- **Référence** : clôture de la dernière séance avant la news.\n"
        "- **Réaction** : variation entre cette référence et la clôture de la séance de la news, "
        "puis 1 et 5 séances plus tard. Une news publiée après 17h30 (heure locale) est rattachée "
        "à la séance suivante : c'est une approximation, la vraie heure de clôture dépend de la place.\n"
        "- **Niveau d'impact** : le mouvement est divisé par l'écart-type des variations journalières "
        "de la valeur (z-score). **Fort** si au moins 2, **Modéré** entre 1 et 2, **Faible** sous 1.\n"
        "- **Limites** : plusieurs news ou événements peuvent tomber le même jour, et le marché entier "
        "peut bouger en même temps. Une news proche d'un mouvement n'en est donc pas forcément la cause."
    )

# ---------- Collecte ----------
col_a, col_b = st.columns(2)
with col_a:
    st.markdown("**Collecter**")
    if st.button("Collecter les news des valeurs suivies"):
        with st.spinner("Collecte en cours (peut prendre un moment)…"):
            nb = collecter(tickers_a_collecter())
        st.success(f"{nb} nouvelle(s) news enregistrée(s).")
with col_b:
    nouveau = st.text_input("Ajouter une valeur au suivi", placeholder="Ticker Yahoo, ex : AL2SI.PA")
    if st.button("Ajouter et collecter") and nouveau.strip():
        t = nouveau.strip().upper()
        with st.spinner(f"Collecte des news de {t}…"):
            nb = collecter([t])
        if nb:
            st.success(f"{nb} news enregistrée(s) pour {t}.")
        else:
            st.warning(f"Aucune news trouvée pour {t}. Vérifiez le ticker (suffixe .PA, .DE…).")

base = db.stats_base()
m1, m2, m3 = st.columns(3)
m1.metric("News enregistrées", base["total"])
m2.metric("Valeurs suivies", base["tickers"])
m3.metric("News depuis le", f"{base['debut']:%d/%m/%Y}" if base["debut"] else "-")

tickers_db = db.tickers_avec_news()
if not tickers_db:
    st.info("La base est vide. Cliquez sur « Collecter les news des valeurs suivies », ou lancez "
            "`python collecte.py` dans un terminal. La base se remplit au fil du temps : plus elle "
            "contient de news, plus l'analyse est fiable.")
    st.stop()

# ---------- Choix de la valeur ----------
nb_par_ticker = dict(tickers_db)
options = list(nb_par_ticker.keys())
defaut = st.session_state.get("ticker")
ticker = st.selectbox(
    "Valeur à analyser", options,
    index=options.index(defaut) if defaut in options else 0,
    format_func=lambda t: f"{nom_du_ticker(t) or t} ({t}) · {nb_par_ticker[t]} news",
)

articles = db.lire_news(ticker)
try:
    df = charger_historique(ticker, "2y", "1d")
except Exception as e:
    st.error(f"Impossible de charger les cours : {e}")
    st.stop()
if df is None or df.empty:
    st.warning("Aucun cours disponible pour cette valeur.")
    st.stop()

apres_cloture = not ticker.endswith(("-USD", "=X"))   # crypto et devises : cotation 24h/24
impacts = calculer_impacts(articles, df, apres_cloture)

st.subheader(nom_du_ticker(ticker) or ticker)
if impacts.empty:
    st.info(f"{len(articles)} news enregistrée(s), mais aucune n'est encore exploitable : "
            "il faut au moins une séance de bourse complète après la publication. Revenez plus tard.")
    st.stop()
if len(impacts) < 30:
    st.warning(f"Échantillon réduit ({len(impacts)} news) : les moyennes ci-dessous ne sont pas "
               "fiables statistiquement. Laissez la collecte tourner quelques semaines.")

# ---------- Chiffres clés ----------
comp = comparer_jours(impacts, df)
k1, k2, k3 = st.columns(3)
k1.metric("News analysées", f"{len(impacts)} / {len(articles)}")
k2.metric("News à impact fort", f"{(impacts['niveau'] == 'Fort').mean() * 100:.0f} %")
if comp:
    k3.metric("Mouvement moyen les jours avec news", f"{comp['avec_news']:.2f} %",
              f"{comp['avec_news'] - comp['sans_news']:+.2f} pt vs autres jours", delta_color="off")
    st.caption(f"Mouvement journalier moyen (valeur absolue) : {comp['avec_news']:.2f} % sur "
               f"{comp['n_avec']} jours avec news, contre {comp['sans_news']:.2f} % sur "
               f"{comp['n_sans']} jours sans news enregistrée.")

st.markdown("**Réaction moyenne du cours après une news**")
st.dataframe(stats_par_horizon(impacts).round(2), hide_index=True)

# ---------- Graphique avec repères ----------
serie = df["Close"].dropna()
serie.index = serie.index.tz_localize(None).normalize()
debut = pd.Timestamp(impacts["seance"].min()) - pd.Timedelta(days=30)
vue = serie[serie.index >= debut]

seances = pd.to_datetime(impacts["seance"])
ys = serie.reindex(seances).values
ok = ~pd.isna(ys)

fig = go.Figure()
fig.add_trace(go.Scatter(x=vue.index, y=vue.values, mode="lines", name="Clôture", line=dict(width=1.5)))
fig.add_trace(go.Scatter(
    x=seances[ok], y=ys[ok], mode="markers", name="News",
    text=impacts["titre"][ok], customdata=impacts["j0"][ok],
    hovertemplate="%{text}<br>Séance : %{customdata:+.2f} %<extra></extra>",
    marker=dict(size=11, color=impacts["j0"][ok], colorscale="RdYlGn", cmid=0,
                showscale=True, colorbar=dict(title="Séance (%)"), line=dict(width=1)),
))
fig.update_layout(height=450, margin=dict(l=10, r=10, t=10, b=10), showlegend=False)
st.plotly_chart(fig)

# ---------- Détail des news ----------
st.markdown("**Détail des news, de la plus marquante à la moins marquante**")
t = impacts.assign(abs_z=impacts["z"].abs()).sort_values("abs_z", ascending=False)
tableau = pd.DataFrame({
    "Date (UTC)": pd.to_datetime(t["date"], utc=True).dt.strftime("%d/%m/%Y %H:%M"),
    "Titre": t["titre"],
    "Séance (%)": t["j0"],
    "+1 séance (%)": t["j1"],
    "+5 séances (%)": t["j5"],
    "Impact": t["niveau"],
    "Lien": t["lien"],
})
st.dataframe(
    tableau, hide_index=True,
    column_config={
        "Lien": st.column_config.LinkColumn("Lien", display_text="Ouvrir"),
        "Séance (%)": st.column_config.NumberColumn(format="%+.2f"),
        "+1 séance (%)": st.column_config.NumberColumn(format="%+.2f"),
        "+5 séances (%)": st.column_config.NumberColumn(format="%+.2f"),
    },
)
st.caption("À titre informatif uniquement. Ceci n'est pas un conseil financier.")
