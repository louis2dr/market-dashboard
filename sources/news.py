"""Actualités : news Yahoo Finance (via yfinance) + flux RSS, avec image et résumé."""
import html
import re
from datetime import datetime, timezone
from urllib.parse import quote

import feedparser
import yfinance as yf

_MIN_DATE = datetime.min.replace(tzinfo=timezone.utc)


def _nettoyer(texte, max_car=260):
    """Enlève le HTML et raccourcit le texte."""
    if not texte:
        return ""
    texte = re.sub(r"<[^>]+>", " ", str(texte))
    texte = html.unescape(texte)
    texte = re.sub(r"\s+", " ", texte).strip()
    if len(texte) > max_car:
        texte = texte[:max_car].rsplit(" ", 1)[0] + "…"
    return texte


def _to_dt(valeur):
    if valeur is None:
        return None
    if isinstance(valeur, (int, float)):
        return datetime.fromtimestamp(valeur, tz=timezone.utc)
    try:
        dt = datetime.fromisoformat(str(valeur).replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _meilleure_image(thumbnail):
    """Choisit une image de taille raisonnable (>= 300 px de large si possible)."""
    if not thumbnail:
        return None
    res = [r for r in (thumbnail.get("resolutions") or []) if r.get("url")]
    if res:
        grandes = [r for r in res if r.get("width", 0) >= 300]
        choix = min(grandes, key=lambda r: r["width"]) if grandes else max(res, key=lambda r: r.get("width", 0))
        return choix["url"]
    return thumbnail.get("originalUrl")


def _article_yf(item):
    """Convertit un élément de yfinance (ancien ou nouveau format) en article."""
    c = item.get("content") or item
    titre = c.get("title")
    lien = (
        (c.get("canonicalUrl") or {}).get("url")
        or (c.get("clickThroughUrl") or {}).get("url")
        or c.get("link")
    )
    if not titre or not lien:
        return None
    return {
        "titre": titre,
        "lien": lien,
        "source": (c.get("provider") or {}).get("displayName") or c.get("publisher") or "",
        "date": _to_dt(c.get("pubDate") or c.get("providerPublishTime")),
        "image": _meilleure_image(c.get("thumbnail")),
        "resume": _nettoyer(c.get("summary") or c.get("description")),
    }


def _image_rss(entry):
    for cle in ("media_content", "media_thumbnail"):
        for m in entry.get(cle) or []:
            if m.get("url"):
                return m["url"]
    for enc in entry.get("enclosures") or []:
        if str(enc.get("type", "")).startswith("image") and enc.get("href"):
            return enc["href"]
    m = re.search(r'<img[^>]+src="([^"]+)"', entry.get("summary", "") or "")
    return m.group(1) if m else None


def _articles_rss(url, source, limite):
    flux = feedparser.parse(url)
    articles = []
    for e in flux.entries[:limite]:
        if not e.get("title") or not e.get("link"):
            continue
        p = e.get("published_parsed")
        articles.append({
            "titre": e["title"],
            "lien": e["link"],
            "source": source,
            "date": datetime(*p[:6], tzinfo=timezone.utc) if p else None,
            "image": _image_rss(e),
            "resume": _nettoyer(e.get("summary") or e.get("description")),
        })
    return articles


def _dedoublonner_et_trier(articles):
    vus, uniques = set(), []
    for a in articles:
        cle = a["titre"].strip().lower()
        if cle not in vus:
            vus.add(cle)
            uniques.append(a)
    return sorted(uniques, key=lambda a: a["date"] or _MIN_DATE, reverse=True)


def get_news_ticker(ticker, limite=10):
    """Actualités d'une valeur (yfinance, sinon flux RSS Yahoo en secours)."""
    articles = []
    try:
        tk = yf.Ticker(ticker)
        try:
            items = tk.get_news(count=max(limite, 10)) or []
        except Exception:
            items = tk.news or []
        for item in items:
            a = _article_yf(item)
            if a:
                articles.append(a)
    except Exception:
        pass
    if not articles:
        url = ("https://feeds.finance.yahoo.com/rss/2.0/headline"
               f"?s={quote(ticker)}&region=US&lang=en-US")
        articles = _articles_rss(url, "Yahoo Finance", limite)
    return _dedoublonner_et_trier(articles)[:limite]


def get_news_generale(limite, tickers, flux_rss):
    """Actualités générales : news d'indices + flux RSS, fusionnées et triées."""
    articles = []
    for t in tickers:
        articles += get_news_ticker(t, limite)
    for nom, url in flux_rss:
        try:
            articles += _articles_rss(url, nom, limite)
        except Exception:
            pass
    return _dedoublonner_et_trier(articles)[:limite]
