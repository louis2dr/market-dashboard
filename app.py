"""Point d'entrée : navigation entre les pages.

Lancer avec :  streamlit run app.py
"""
import streamlit as st

st.set_page_config(page_title="Dashboard marché", layout="wide")

# Empêche la traduction automatique du navigateur (Google Traduire), qui bloque
# la mise à jour des textes (titres, légendes…) quand on change de valeur.
_ANTI_TRADUCTION = """<script>
const d = window.parent.document;
d.documentElement.lang = "fr";
d.documentElement.setAttribute("translate", "no");
if (!d.querySelector('meta[name="google"]')) {
    const m = d.createElement("meta");
    m.name = "google";
    m.content = "notranslate";
    d.head.appendChild(m);
}
</script>"""
try:
    st.iframe(_ANTI_TRADUCTION, height=1)          # Streamlit récent
except AttributeError:
    import streamlit.components.v1 as components   # anciennes versions
    components.html(_ANTI_TRADUCTION, height=0)

from sidebar import afficher_sidebar  # noqa: E402

accueil = st.Page("views/accueil.py", title="Accueil", icon="🏠", default=True)
detail = st.Page("views/detail.py", title="Détail d'une action", icon="📈")
impact = st.Page("views/impact.py", title="Impact des news", icon="🧪")

pg = st.navigation([accueil, detail, impact])
afficher_sidebar()
pg.run()
