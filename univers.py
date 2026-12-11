"""Liste des valeurs disponibles dans l'index latéral.

Format : "Nom affiché": "ticker Yahoo Finance".
Listes indicatives (les compositions d'indices changent) : ajoutez ou
retirez ce que vous voulez. Un ticker absent de la liste peut quand même
être ouvert via la barre de recherche.
"""

import instruments

UNIVERS = {
    "Indices": {
        "CAC 40": "^FCHI",
        "S&P 500": "^GSPC",
        "Nasdaq": "^IXIC",
        "Dow Jones": "^DJI",
        "DAX": "^GDAXI",
        "FTSE 100": "^FTSE",
        "Euro Stoxx 50": "^STOXX50E",
        "Nikkei 225": "^N225",
    },
    "CAC 40": {
        "Air Liquide": "AI.PA",
        "Airbus": "AIR.PA",
        "ArcelorMittal": "MT.AS",
        "AXA": "CS.PA",
        "BNP Paribas": "BNP.PA",
        "Bouygues": "EN.PA",
        "Capgemini": "CAP.PA",
        "Carrefour": "CA.PA",
        "Crédit Agricole": "ACA.PA",
        "Danone": "BN.PA",
        "Dassault Systèmes": "DSY.PA",
        "Engie": "ENGI.PA",
        "EssilorLuxottica": "EL.PA",
        "Eurofins": "ERF.PA",
        "Hermès": "RMS.PA",
        "Kering": "KER.PA",
        "L'Oréal": "OR.PA",
        "Legrand": "LR.PA",
        "LVMH": "MC.PA",
        "Michelin": "ML.PA",
        "Orange": "ORA.PA",
        "Pernod Ricard": "RI.PA",
        "Publicis": "PUB.PA",
        "Renault": "RNO.PA",
        "Safran": "SAF.PA",
        "Saint-Gobain": "SGO.PA",
        "Sanofi": "SAN.PA",
        "Schneider Electric": "SU.PA",
        "Société Générale": "GLE.PA",
        "Stellantis": "STLAP.PA",
        "STMicroelectronics": "STMPA.PA",
        "Teleperformance": "TEP.PA",
        "Thales": "HO.PA",
        "TotalEnergies": "TTE.PA",
        "Veolia": "VIE.PA",
        "Vinci": "DG.PA",
    },
    "États-Unis": {
        "Apple": "AAPL",
        "Microsoft": "MSFT",
        "Nvidia": "NVDA",
        "Alphabet (Google)": "GOOGL",
        "Amazon": "AMZN",
        "Meta": "META",
        "Tesla": "TSLA",
        "Berkshire Hathaway": "BRK-B",
        "Broadcom": "AVGO",
        "JPMorgan Chase": "JPM",
        "Visa": "V",
        "Mastercard": "MA",
        "UnitedHealth": "UNH",
        "ExxonMobil": "XOM",
        "Chevron": "CVX",
        "Johnson & Johnson": "JNJ",
        "Walmart": "WMT",
        "Procter & Gamble": "PG",
        "Home Depot": "HD",
        "Costco": "COST",
        "Netflix": "NFLX",
        "AMD": "AMD",
        "Oracle": "ORCL",
        "Salesforce": "CRM",
        "Adobe": "ADBE",
        "Coca-Cola": "KO",
        "PepsiCo": "PEP",
        "Bank of America": "BAC",
        "Disney": "DIS",
        "Intel": "INTC",
        "Cisco": "CSCO",
        "McDonald's": "MCD",
        "Nike": "NKE",
        "Pfizer": "PFE",
        "AbbVie": "ABBV",
        "Merck": "MRK",
        "Eli Lilly": "LLY",
        "Boeing": "BA",
        "Qualcomm": "QCOM",
        "IBM": "IBM",
        "Uber": "UBER",
        "PayPal": "PYPL",
    },
    "Allemagne": {
        "SAP": "SAP.DE",
        "Siemens": "SIE.DE",
        "Allianz": "ALV.DE",
        "Deutsche Telekom": "DTE.DE",
        "Mercedes-Benz": "MBG.DE",
        "BMW": "BMW.DE",
        "Volkswagen": "VOW3.DE",
        "BASF": "BAS.DE",
        "Adidas": "ADS.DE",
        "Deutsche Bank": "DBK.DE",
        "Infineon": "IFX.DE",
        "Munich Re": "MUV2.DE",
    },
    "Europe (autres)": {
        "ASML": "ASML.AS",
        "Nestlé": "NESN.SW",
        "Novartis": "NOVN.SW",
        "Roche": "RO.SW",
        "Novo Nordisk": "NOVO-B.CO",
        "Shell": "SHEL.L",
        "AstraZeneca": "AZN.L",
        "HSBC": "HSBA.L",
        "Unilever": "ULVR.L",
        "BP": "BP.L",
    },
    "Crypto": {
        "Bitcoin": "BTC-USD",
        "Ethereum": "ETH-USD",
        "Solana": "SOL-USD",
        "XRP": "XRP-USD",
    },
    "Matières premières & devises": {
        "Or": "GC=F",
        "Pétrole (WTI)": "CL=F",
        "Argent": "SI=F",
        "EUR / USD": "EURUSD=X",
        "USD / JPY": "JPY=X",
    },
}

# Catégories utilisées pour le palmarès (hausses / baisses) de l'accueil
CATEGORIES_PALMARES = ["CAC 40", "États-Unis", "Allemagne", "Europe (autres)", "Crypto"]

# ticker -> nom (sans doublon)
_NOMS = {}
for _cat, _valeurs in UNIVERS.items():
    for _nom, _ticker in _valeurs.items():
        _NOMS.setdefault(_ticker, _nom)


def nom_du_ticker(ticker):
    """Nom affiché d'un ticker (listes ci-dessus, sinon annuaire complet), ou None."""
    nom = _NOMS.get(ticker)
    if nom:
        return nom
    fiche = instruments.obtenir(ticker)
    return fiche["nom"] if fiche else None


def tickers_palmares():
    return list({t for c in CATEGORIES_PALMARES for t in UNIVERS[c].values()})


def filtrer(recherche, categorie):
    """Retourne [(nom, ticker), ...] selon la recherche et la catégorie."""
    recherche = (recherche or "").strip().lower()
    if categorie == "Toutes":
        items = list(dict.fromkeys((n, t) for t, n in _NOMS.items()))
    else:
        items = list(UNIVERS[categorie].items())
    if recherche:
        items = [(n, t) for n, t in items if recherche in n.lower() or recherche in t.lower()]
    return items
