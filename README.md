# Market Dashboard

Tableau de bord boursier en Python (Streamlit) : cours en chandeliers, actualités avec image et résumé, mesure de l'**impact des news sur le cours**, et un annuaire de plus de 130 000 actions, ETF, cryptos et devises.

> **Avertissement** : cet outil est fourni à titre informatif et pédagogique. Il ne constitue pas un conseil en investissement. Les données sont différées et peuvent être incomplètes ou erronées.


## Fonctionnalités

- **Accueil** : grands indices avec leur variation, plus fortes hausses et baisses du jour, actualités à la une.
- **Détail d'une valeur** : graphique en chandeliers avec volume et moyennes mobiles (20 et 50), chiffres clés, actualités et description de la société.
- **Mesurer A → B** : choisissez deux points sur la courbe (curseur ou sélection sur le graphique) pour obtenir la variation en %, tester un seuil (« le cours a-t-il évolué de plus de x % ? »), et voir les news publiées entre les deux dates.
- **Impact des news** : pour chaque news enregistrée, variation du cours à la séance de la news, à +1 et à +5 séances, avec un niveau d'impact (faible, modéré, fort) comparé à l'amplitude habituelle de la valeur.
- **Annuaire complet** : recherche par nom ou ticker, filtres par type, pays, place de cotation et secteur, sans tenir compte des accents.
- **Actualités** avec image et résumé, via Yahoo Finance et des flux RSS configurables.
- Multiplateforme : Windows, macOS et Linux.

## Installation

Prérequis : **Python 3.10 ou plus** et une connexion internet.

```bash
git clone https://github.com/VOTRE-COMPTE/market-dashboard.git
cd market-dashboard

python3 -m venv .venv

# macOS / Linux
source .venv/bin/activate
# Windows (PowerShell)
.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

### Importer l'annuaire des valeurs (une seule fois)

```bash
python importer_univers.py
```

Cette commande télécharge environ 35 Mo depuis [FinanceDatabase](https://github.com/JerBouma/FinanceDatabase) et crée une base locale `data/univers.db`. Pour mettre l'annuaire à jour plus tard : `python importer_univers.py --force`.
Sans cette étape, l'application fonctionne avec une liste plus courte (indices, CAC 40, principales valeurs américaines et européennes).

### Lancer l'application

```bash
streamlit run app.py
```

Le navigateur s'ouvre sur `http://localhost:8501`.

## Utilisation

- La **barre latérale** permet de rechercher une valeur. Pour un ticker absent de la liste, tapez-le et cliquez sur « Ouvrir ».
- Les tickers suivent le format de **Yahoo Finance** : le ticker, suivi du suffixe de la place de cotation.

| Place | Suffixe | Exemple |
|---|---|---|
| États-Unis | aucun | `AAPL` |
| Paris | `.PA` | `MC.PA` |
| Allemagne (Xetra) | `.DE` | `SAP.DE` |
| Amsterdam | `.AS` | `ASML.AS` |
| Londres | `.L` | `SHEL.L` |
| Suisse | `.SW` | `RO.SW` |

### Collecter les news dans la durée

L'analyse d'impact a besoin d'un historique de news, et Yahoo ne fournit que les plus récentes. Les news des valeurs que vous consultez sont enregistrées automatiquement. Pour alimenter la base en continu, y compris quand l'application est fermée :

```bash
python collecte.py --boucle 30      # collecte toutes les 30 minutes
```

La liste des valeurs suivies se règle dans `config.py` (`TICKERS_SUIVIS`). Tant que l'échantillon est petit (moins de 30 news analysées), l'application le signale : les moyennes ne sont alors pas fiables.

## Configuration

| Fichier | Rôle |
|---|---|
| `config.py` | périodes affichées, durée du cache, flux RSS, valeurs suivies pour la collecte |
| `univers.py` | listes rapides de la barre latérale (indices, CAC 40, valeurs US…) |

## Structure du projet

```
market-dashboard/
├── app.py                # point d'entrée et navigation
├── config.py             # réglages
├── univers.py            # listes de valeurs
├── instruments.py        # annuaire SQLite (recherche, filtres)
├── importer_univers.py   # import de l'annuaire
├── db.py                 # base SQLite des news
├── collecte.py           # collecte des news en continu
├── cache.py              # chargement des données avec cache
├── sidebar.py            # barre latérale
├── ui.py                 # cartes d'actualités
├── mesure.py             # interface de l'outil « Mesurer A → B »
├── analyse/              # calculs (impact des news, mesure A → B)
├── sources/              # récupération des prix et des news
├── views/                # pages : accueil, détail, impact
└── data/                 # bases locales (non versionnées)
```

## Méthode d'analyse de l'impact

Sur des cours journaliers : la référence est la clôture de la dernière séance **avant** la news. La réaction est mesurée à la clôture de la séance de la news, puis 1 et 5 séances plus tard. Une news publiée après 17h30 (heure locale, approximation) est rattachée à la séance suivante. Le niveau d'impact compare le mouvement à l'écart-type des variations journalières de la valeur (z-score : fort à partir de 2, modéré entre 1 et 2).

Limites : plusieurs événements peuvent survenir le même jour, et le marché entier peut bouger en même temps. **Une news proche d'un mouvement n'en est pas forcément la cause.**

## Dépannage

- **`externally-managed-environment`** (macOS, Linux) : utilisez un environnement virtuel (`python3 -m venv .venv`), comme indiqué ci-dessus.
- **`pip` introuvable** : utilisez `python -m pip install -r requirements.txt`.
- **Message « No data found, symbol may be delisted »** dans le terminal : le ticker n'existe plus ou n'est pas couvert par Yahoo. L'application l'ignore, mais la valeur n'affichera pas de cours.
- **Texte de la page figé après un changement de valeur** : c'est la traduction automatique du navigateur. L'application demande déjà au navigateur de ne pas traduire la page ; si cela persiste, désactivez la traduction pour ce site.

## Sources et limites

- **Cours et actualités** : Yahoo Finance, via la bibliothèque non officielle [`yfinance`](https://github.com/ranaroussani/yfinance). Les données sont différées (environ 15 minutes) et soumises aux conditions d'utilisation de Yahoo. Ce projet est destiné à un **usage personnel et pédagogique**.
- **Annuaire des valeurs** : [FinanceDatabase](https://github.com/JerBouma/FinanceDatabase) (licence MIT), base communautaire qui peut contenir des erreurs ou des tickers obsolètes.
- **Actualités RSS** : flux configurables dans `config.py`, soumis aux conditions de leurs éditeurs. Les news ne sont stockées que dans votre base locale et ne sont pas redistribuées.
- Aucune donnée n'est incluse dans ce dépôt : les bases locales sont générées sur votre machine.

## Technologies

Python, [Streamlit](https://streamlit.io), [Plotly](https://plotly.com/python/), pandas, SQLite, yfinance, feedparser.

## Licence

Distribué sous licence MIT. Voir le fichier [`LICENSE`](LICENSE).
