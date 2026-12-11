"""Télécharge l'annuaire FinanceDatabase et le range dans data/univers.db.

Source : https://github.com/JerBouma/FinanceDatabase (base communautaire).
Les fichiers sont lus directement (CSV compressés), sans installer le paquet.

    python importer_univers.py            # premier import
    python importer_univers.py --force    # re-télécharge une version à jour
"""
import argparse
import sys
import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd

import instruments

URL = "https://raw.githubusercontent.com/JerBouma/FinanceDatabase/main/compression/"
CACHE = Path(__file__).resolve().parent / "data" / "cache"


def telecharger(nom, force=False):
    """Télécharge `nom`.bz2 dans data/cache (réutilisé tant qu'on ne force pas)."""
    CACHE.mkdir(parents=True, exist_ok=True)
    cible = CACHE / f"{nom}.bz2"
    if cible.exists() and not force:
        print(f"  {nom} : déjà téléchargé")
        return cible
    print(f"  {nom} : téléchargement…", flush=True)
    tmp = cible.with_suffix(".tmp")
    urllib.request.urlretrieve(URL + f"{nom}.bz2", tmp)
    tmp.replace(cible)
    return cible


def _lire(chemin, colonnes):
    df = pd.read_csv(chemin, compression="bz2", usecols=colonnes, dtype=str)
    if "delisted" in df:
        df = df[df["delisted"].str.lower() != "true"]     # on écarte les valeurs retirées de la cote
    return df


def _base(df, type_, nom, pays, secteur, devise, taille):
    return pd.DataFrame({
        "ticker": df["symbol"], "nom": nom, "type": type_, "pays": pays,
        "secteur": secteur, "bourse": df["exchange"], "devise": devise, "taille": taille,
    })


def actions(chemin):
    df = _lire(chemin, ["symbol", "name", "currency", "sector", "exchange", "country",
                        "market_cap", "isin", "delisted"])
    taille = df["market_cap"].map(instruments.TAILLES).fillna(9).astype(int)
    out = _base(df, "Action", df["name"], df["country"], df["sector"], df["currency"], taille)
    out["isin"] = df["isin"]
    return marquer_places(out)


def marquer_places(df):
    """Repère la place d'origine de chaque société (ex. Paris pour la France).

    - une place est « d'origine » pour un pays si elle compte au moins 55 % des
      sociétés de la place principale de ce pays (et au moins 15) ;
    - une cotation croisée (ex. LVMH à Milan ou Vienne) est masquée par défaut dès que
      la société est aussi cotée sur sa place d'origine, sinon on la garde.
    """
    df = df.copy()
    # places secondaires + cotations « 0XXX.L » de Londres (miroirs de titres étrangers)
    secondaire = df["bourse"].isin(instruments.PLACES_SECONDAIRES) | df["ticker"].str.match(r"^0[0-9A-Z]{3}\.L$")
    ref = df[~secondaire & df["pays"].notna()]
    n = ref.groupby(["pays", "bourse"]).size().rename("n").reset_index()
    n["part"] = n["n"] / n.groupby("pays")["n"].transform("max")
    origine = set(map(tuple, n.loc[(n["n"] >= 15) & (n["part"] >= 0.55), ["pays", "bourse"]].values))

    df["domestique"] = [(p, b) in origine for p, b in zip(df["pays"], df["bourse"])]
    a_une_origine = df.groupby("isin")["domestique"].transform("any").fillna(False).astype(bool)
    garder = df["domestique"] | ~a_une_origine | df["isin"].isna()
    df["principal"] = (~secondaire & garder).astype(int)
    return df.drop(columns=["isin"])


def etfs(chemin):
    df = _lire(chemin, ["symbol", "name", "currency", "category_group", "exchange", "delisted"])
    return _base(df, "ETF", df["name"], None, df["category_group"], df["currency"], 6)


def cryptos(chemin):
    df = _lire(chemin, ["symbol", "name", "currency", "exchange"])
    df = df[df["currency"] == "USD"]                      # une seule paire par crypto
    return _base(df, "Crypto", df["name"], None, None, "USD", 7)


def devises(chemin):
    df = _lire(chemin, ["symbol", "name", "exchange"])
    return _base(df, "Devise", df["name"], None, None, None, 8)


def construire(force=False):
    morceaux = []
    for fichier, fonction in (("equities", actions), ("etfs", etfs),
                              ("cryptos", cryptos), ("currencies", devises)):
        chemin = telecharger(fichier, force)
        df = fonction(chemin)
        if "domestique" not in df:
            df["domestique"] = False
            df["principal"] = (~df["bourse"].isin(instruments.PLACES_SECONDAIRES)).astype(int)
        print(f"  {fichier} : {len(df):,} valeurs".replace(",", " "))
        morceaux.append(df)

    df = pd.concat(morceaux, ignore_index=True)
    df = df.dropna(subset=["ticker"]).drop_duplicates("ticker")
    df["ticker"] = df["ticker"].str.strip()
    df["nom"] = df["nom"].fillna(df["ticker"])
    df["rang_place"] = (~df["domestique"].astype(bool)).astype(int)
    df["ticker_l"] = df["ticker"].str.lower()
    df["nom_n"] = df["nom"].map(instruments.normaliser)
    return df


def main():
    parser = argparse.ArgumentParser(description="Import de l'annuaire de valeurs")
    parser.add_argument("--force", action="store_true", help="re-télécharger les fichiers")
    args = parser.parse_args()

    print("Import de l'annuaire (quelques minutes la première fois)…")
    try:
        df = construire(args.force)
    except (urllib.error.URLError, OSError) as e:
        print(f"\nTéléchargement impossible : {e}\nVérifiez votre connexion internet et relancez.")
        sys.exit(1)
    instruments.remplacer(df)
    print(f"\nTerminé : {len(df):,} valeurs enregistrées dans {instruments.DB_PATH}".replace(",", " "))


if __name__ == "__main__":
    main()
