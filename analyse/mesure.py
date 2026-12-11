"""Mesure de l'évolution du cours entre un point A et un point B."""


def mesurer(closes, i, j):
    """closes : Series de cours ; i, j : positions des deux points (ordre indifférent)."""
    i, j = sorted((int(i), int(j)))
    seg = closes.iloc[i:j + 1]
    pa, pb = float(closes.iloc[i]), float(closes.iloc[j])
    haut, bas = float(seg.max()), float(seg.min())
    return {
        "debut": closes.index[i],
        "fin": closes.index[j],
        "prix_a": pa,
        "prix_b": pb,
        "variation_abs": pb - pa,
        "variation_pct": (pb / pa - 1) * 100,
        "nb_points": j - i,
        "plus_haut": haut,
        "plus_bas": bas,
        "baisse_max_pct": float((seg / seg.cummax() - 1).min() * 100),
    }
