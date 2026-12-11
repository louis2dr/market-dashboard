"""Éléments d'interface réutilisables : cartes d'actualités et navigation."""
import html

import streamlit as st


def ouvrir_ticker(ticker):
    """Mémorise la valeur choisie et ouvre la page détail."""
    st.session_state["ticker"] = ticker
    st.switch_page("views/detail.py")


def _fmt_date(dt):
    return dt.astimezone().strftime("%d/%m/%Y %H:%M") if dt else ""


def _carte_html(a):
    lien = html.escape(a["lien"], quote=True)
    morceaux = []
    if a.get("image"):
        img = html.escape(a["image"], quote=True)
        morceaux.append(
            f'<a href="{lien}" target="_blank" rel="noopener noreferrer">'
            f'<img src="{img}" referrerpolicy="no-referrer" loading="lazy" '
            'style="width:100%;height:170px;object-fit:cover;border-radius:6px;"></a>'
        )
    morceaux.append(
        '<div style="font-weight:600;margin:8px 0 2px 0;line-height:1.3;">'
        f'<a href="{lien}" target="_blank" rel="noopener noreferrer">{html.escape(a["titre"])}</a></div>'
    )
    meta = " · ".join(x for x in [a.get("source"), _fmt_date(a.get("date"))] if x)
    if meta:
        morceaux.append(f'<div style="opacity:.6;font-size:.8rem;">{html.escape(meta)}</div>')
    if a.get("resume"):
        morceaux.append(f'<div style="font-size:.9rem;margin-top:6px;">{html.escape(a["resume"])}</div>')
    return "".join(morceaux)


def afficher_news(articles, colonnes=3):
    """Affiche les articles en grille de cartes (image, titre, résumé, lien)."""
    if not articles:
        st.info("Aucune actualité trouvée pour le moment.")
        return
    for debut in range(0, len(articles), colonnes):
        cols = st.columns(colonnes)
        for col, a in zip(cols, articles[debut:debut + colonnes]):
            with col:
                with st.container(border=True):
                    st.markdown(_carte_html(a), unsafe_allow_html=True)
