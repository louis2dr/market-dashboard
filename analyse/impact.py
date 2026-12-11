"""Mesure de l'impact des news sur le cours (aucune dépendance à Streamlit).

Méthode, sur cours journaliers :
- référence    = clôture de la dernière séance AVANT la news ;
- séance 0     = première séance après la publication (si la news sort après
                 HEURE_CLOTURE, la réaction est comptée à la séance suivante) ;
- horizons     = variation (%) entre la référence et la clôture de la séance 0,
                 +1 et +5 ;
- z-score      = variation de la séance 0 / écart-type des variations
                 journalières : « combien de fois un mouvement ordinaire ».
"""
import numpy as np
import pandas as pd

HORIZONS = (0, 1, 5)
LIBELLES = {0: "Séance de la news", 1: "+1 séance", 5: "+5 séances"}
HEURE_CLOTURE = 17.5   # 17h30, heure locale de la place (approximation)

COLONNES = ["date", "titre", "lien", "source", "seance", "j0", "j1", "j5", "z", "niveau"]


def niveau(z):
    if pd.isna(z):
        return "n/a"
    a = abs(z)
    return "Fort" if a >= 2 else "Modéré" if a >= 1 else "Faible"


def _dates_locales(closes):
    return closes.index.tz_localize(None).normalize()


def _position_reaction(dt, dates, tz, apres_cloture):
    """Indice de la première séance qui réagit à la news."""
    ts = pd.Timestamp(dt)
    if ts.tzinfo is None:
        ts = ts.tz_localize("UTC")
    ts = ts.tz_convert(tz if tz is not None else "UTC").tz_localize(None)
    jour = ts.normalize()
    if apres_cloture and ts.hour + ts.minute / 60 >= HEURE_CLOTURE:
        jour += pd.Timedelta(days=1)
    return int(dates.searchsorted(jour))


def calculer_impacts(articles, df, apres_cloture=True):
    """DataFrame : une ligne par news exploitable (avec sa réaction du cours)."""
    vide = pd.DataFrame(columns=COLONNES)
    if df is None or df.empty or "Close" not in df:
        return vide
    closes = df["Close"].dropna()
    if len(closes) < 30:
        return vide

    tz = closes.index.tz
    dates = _dates_locales(closes)
    sigma = closes.pct_change().std() * 100

    lignes = []
    for a in articles:
        pos = _position_reaction(a["date"], dates, tz, apres_cloture)
        ref = pos - 1
        if ref < 0 or pos >= len(closes):
            continue            # news antérieure aux données, ou pas encore de séance après
        p_ref = closes.iloc[ref]
        ligne = {"date": a["date"], "titre": a["titre"], "lien": a["lien"],
                 "source": a.get("source", ""), "seance": dates[pos].date()}
        for h in HORIZONS:
            i = pos + h
            ligne[f"j{h}"] = (closes.iloc[i] / p_ref - 1) * 100 if i < len(closes) else np.nan
        ligne["z"] = ligne["j0"] / sigma if sigma and sigma > 0 else np.nan
        ligne["niveau"] = niveau(ligne["z"])
        lignes.append(ligne)

    return pd.DataFrame(lignes, columns=COLONNES) if lignes else vide


def stats_par_horizon(impacts):
    """Moyenne, médiane, % de hausses… pour chaque horizon."""
    lignes = []
    for h in HORIZONS:
        s = impacts[f"j{h}"].dropna().astype(float)
        if s.empty:
            continue
        lignes.append({
            "Horizon": LIBELLES[h],
            "Nb de news": len(s),
            "Moyenne (%)": s.mean(),
            "Médiane (%)": s.median(),
            "Part de hausses (%)": (s > 0).mean() * 100,
            "Écart-type (%)": s.std() if len(s) > 1 else np.nan,
        })
    return pd.DataFrame(lignes)


def comparer_jours(impacts, df):
    """Mouvement moyen (valeur absolue) les jours avec news vs les autres jours."""
    if impacts.empty:
        return {}
    closes = df["Close"].dropna()
    rend = closes.pct_change().abs().dropna() * 100
    jours = rend.index.tz_localize(None).normalize().date
    masque = np.isin(jours, list(set(impacts["seance"])))
    if masque.sum() == 0 or (~masque).sum() == 0:
        return {}
    return {
        "avec_news": float(rend[masque].mean()),
        "sans_news": float(rend[~masque].mean()),
        "n_avec": int(masque.sum()),
        "n_sans": int((~masque).sum()),
    }
