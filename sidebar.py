"""Index latéral : recherche + liste de valeurs cliquables."""
import streamlit as st

import instruments
from ui import ouvrir_ticker
from univers import UNIVERS, filtrer

ANNUAIRE = "Tout l'annuaire (actions, ETF, crypto…)"
TOUS = "Tous"
NB_RESULTATS = 50


@st.cache_data(show_spinner=False)
def _options(colonne, type_, version):
    return instruments.options(colonne, type_)


def _libelle_bourse(code):
    if code == TOUS:
        return code
    nom = instruments.NOMS_BOURSES.get(code)
    return f"{nom} ({code})" if nom else code


def _recherche_annuaire(recherche):
    """Filtres + recherche dans l'annuaire complet. Retourne (résultats, total)."""
    version = instruments.version()
    with st.expander("Filtres"):
        type_ = st.selectbox("Type", [TOUS] + instruments.TYPES)
        t = "" if type_ == TOUS else type_
        pays = st.selectbox("Pays", [TOUS] + _options("pays", t, version))
        bourse = st.selectbox("Place de cotation", [TOUS] + _options("bourse", t, version),
                              format_func=_libelle_bourse)
        secteur = st.selectbox("Secteur / catégorie", [TOUS] + _options("secteur", t, version))
        secondaires = st.checkbox("Inclure les places secondaires (Francfort, OTC…)")

    lignes, total = instruments.chercher(
        recherche, t,
        "" if pays == TOUS else pays,
        "" if bourse == TOUS else bourse,
        "" if secteur == TOUS else secteur,
        secondaires, NB_RESULTATS,
    )
    return [(l["nom"], l["ticker"], l["bourse"] or "") for l in lignes], total


def afficher_sidebar():
    with st.sidebar:
        st.divider()
        st.markdown("### Valeurs")
        recherche = st.text_input("Rechercher", placeholder="Nom ou ticker (ex : LVMH, AIR.PA)")

        annuaire_ok = instruments.disponible()
        categories = ([ANNUAIRE] if annuaire_ok else []) + ["Toutes"] + list(UNIVERS.keys())
        categorie = st.selectbox("Marché", categories)

        total = None
        if categorie == ANNUAIRE:
            resultats, total = _recherche_annuaire(recherche)
        else:
            resultats = [(n, t, "") for n, t in filtrer(recherche, categorie)]

        # Un ticker saisi à la main, même hors liste, peut être ouvert directement
        saisie = recherche.strip().upper()
        if saisie and " " not in saisie and saisie not in [t for _, t, _ in resultats]:
            if st.button(f"Ouvrir « {saisie} »", key="ouvrir_saisie"):
                ouvrir_ticker(saisie)

        if total is not None:
            texte = f"{total:,} résultat(s)".replace(",", " ")
            if total > len(resultats):
                texte += f" · {len(resultats)} affichés, précisez la recherche"
            st.caption(texte)

        with st.container(height=420):
            if not resultats:
                st.caption("Aucun résultat.")
            for nom, ticker, bourse in resultats:
                libelle = f"{nom[:42]}  ·  {ticker}" + (f"  ·  {bourse}" if bourse else "")
                if st.button(libelle, key=f"side_{ticker}"):
                    ouvrir_ticker(ticker)

        if annuaire_ok:
            infos = instruments.infos()
            st.caption(f"Annuaire : {infos['nb']:,} valeurs · importé le {infos['date']}".replace(",", " "))
        else:
            st.caption("Annuaire complet non importé : lancez `python importer_univers.py` "
                       "dans un terminal, puis rechargez la page.")

        if st.button("Rafraîchir les données"):
            st.cache_data.clear()
            st.rerun()
