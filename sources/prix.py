"""Récupération des cours via yfinance (données différées d'environ 15 min)."""
import pandas as pd
import yfinance as yf

_CLES_INFO = [
    "longName", "shortName", "currency", "sector", "industry", "website",
    "marketCap", "trailingPE", "fiftyTwoWeekHigh", "fiftyTwoWeekLow",
    "longBusinessSummary", "country",
]


def get_historique(ticker: str, period: str, interval: str) -> pd.DataFrame:
    """DataFrame OHLCV (Open, High, Low, Close, Volume)."""
    return yf.Ticker(ticker).history(period=period, interval=interval)


def get_variations(tickers) -> pd.DataFrame:
    """Dernier cours et variation (%) vs la séance précédente, pour plusieurs tickers."""
    tickers = list(tickers)
    colonnes = ["ticker", "prix", "variation"]
    data = yf.download(tickers, period="5d", interval="1d", progress=False,
                       auto_adjust=True, threads=True)
    if data is None or data.empty:
        return pd.DataFrame(columns=colonnes)
    closes = data["Close"]
    if isinstance(closes, pd.Series):
        closes = closes.to_frame(tickers[0])
    lignes = []
    for t in closes.columns:
        s = closes[t].dropna()
        if len(s) >= 2:
            lignes.append({
                "ticker": t,
                "prix": float(s.iloc[-1]),
                "variation": float((s.iloc[-1] / s.iloc[-2] - 1) * 100),
            })
    return pd.DataFrame(lignes, columns=colonnes)


def get_info(ticker: str) -> dict:
    """Infos société (secteur, capitalisation, description…). Vide si indisponible."""
    try:
        info = yf.Ticker(ticker).info or {}
    except Exception:
        return {}
    return {k: info[k] for k in _CLES_INFO if k in info}
