"""Le court de nuit : le decor de la connexion, et le film de la saison.

Un seul fichier (`court.html`) dessine les deux. Il ne recoit que des donnees
deja mises dans l'unite d'affichage, et n'ecrit que du texte -- jamais du HTML
venu de la base.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import pandas as pd

from affichage import argent, date_courte
from calculs import par_jour


@lru_cache(maxsize=1)
def _gabarit() -> str:
    return (Path(__file__).resolve().parent / "court.html").read_text(encoding="utf-8")


def page(donnees: dict) -> str:
    # « </ » fermerait la balise de script depuis l'interieur d'un texte.
    brut = json.dumps(donnees, ensure_ascii=False).replace("</", "<\\/")
    return _gabarit().replace("__DONNEES__", brut)


def scene() -> str:
    """Le court vide et son echange, sans aucune donnee."""
    return page({"mode": "scene"})


def donnees_du_film(d: pd.DataFrame, nom: str, unites: bool) -> dict:
    """Un point par JOURNEE de paris : cumuls, attendu, ROI, surface du jour."""
    j = par_jour(d)
    surface = d.groupby(d["quand"].dt.normalize())["Surface"].agg(
        lambda s: s.value_counts().index[0] if s.notna().any() else "")
    c, a, n = j["gain"].cumsum(), j["attendu"].cumsum(), j["paris"].cumsum()
    m = j["mise"].cumsum()
    dec = 1 if unites else 0
    plusieurs = j["jour"].dt.year.nunique() > 1
    jours = [{"t": int(q.value // 86_400_000_000_000), "d": date_courte(q, plusieurs),
              "c": round(float(ci), 2), "a": round(float(ai), 2), "n": int(ni),
              "r": round(float(ci / mi * 100), 2) if mi > 0 else 0.0, "s": str(surface[q])}
             for q, ci, ai, ni, mi in zip(j["jour"], c, a, n, m)]
    return {
        "mode": "film", "nom": nom, "dec": dec, "suffixe": "\u00a0u" if unites else "\u00a0€",
        "resume": f"{nom} : {argent(c.iloc[-1], signe=True, unites=unites)} "
                  f"en {int(n.iloc[-1])} paris", "jours": jours}
