"""Les matchs a venir et leurs occasions. Des calculs, sans affichage."""

from __future__ import annotations

import pandas as pd

from config import BOOKMAKER_MARGIN_FACTOR, MAX_PRED_BETABLE, MIN_PRED_BETABLE
from utils import LEVEL_MAP, ROUND_MAP, SURFACE_MAP

#: L'avantage a partir duquel un cote est une « occasion », en %.
AVANTAGE_MIN = 2.0


def avantage(prix, juste, exchange: bool) -> float | None:
    """L'avantage, en %, a CE prix-la.

    Sur l'exchange la commission mange une part du gain : on la retire, comme
    partout ailleurs sur le site. L'ancienne page l'oubliait, et montrait des
    occasions qui n'en etaient plus une fois la commission payee. Le prix
    d'un bookmaker, lui, est deja net.
    """
    prix, juste = pd.to_numeric(prix, errors="coerce"), pd.to_numeric(juste, errors="coerce")
    if not (prix > 1 and juste > 1):
        return None
    if exchange:
        prix = (prix - 1) * BOOKMAKER_MARGIN_FACTOR + 1
    return float((prix / juste - 1) * 100)


def preparer(brut: pd.DataFrame) -> pd.DataFrame:
    """Une ligne par match, les deux camps cote a cote."""
    lignes = []
    for r in brut.to_dict("records"):
        camps = []
        for nom, prix, juste, source in (
                ("winner_name", "max_odds1", "winner_pred", "w_odds_source"),
                ("loser_name", "max_odds2", "loser_pred", "l_odds_source")):
            ex = str(r.get(source) or "").startswith("WS_odds")
            av = avantage(r.get(prix), r.get(juste), ex)
            j = pd.to_numeric(r.get(juste), errors="coerce")
            camps.append({"nom": str(r.get(nom) or "?"), "prix": pd.to_numeric(r.get(prix), errors="coerce"),
                          "juste": j, "avantage": av, "exchange": ex,
                          "occasion": av is not None and av > AVANTAGE_MIN
                          and MIN_PRED_BETABLE <= j <= MAX_PRED_BETABLE})
        a, b = camps
        lignes.append({
            "ID_MATCH": r.get("ID_MATCH"), "ID_TENNET": r.get("ID_TENNET"),
            "Match": f"{a['nom']} - {b['nom']}", "a": a, "b": b,
            "Compétition": str(r.get("compet") or "").title(),
            "Tournoi": str(r.get("tourney_name") or ""),
            "Level": LEVEL_MAP.get(str(r.get("tourney_level") or "").upper(), ""),
            "Surface": SURFACE_MAP.get(str(r.get("surface") or "").title(), str(r.get("surface") or "")),
            "Round": ROUND_MAP.get(str(r.get("round") or "").upper(), str(r.get("round") or "")),
            "Date": r.get("tourney_date"), "maj": r.get("odds_maj"),
            "lien": lien if isinstance(lien := r.get("odds_lien"), str) and lien else None,
            "occasion": a["occasion"] or b["occasion"],
            "meilleur": max(a["avantage"] if a["avantage"] is not None else -999.0,
                            b["avantage"] if b["avantage"] is not None else -999.0),
        })
    out = pd.DataFrame(lignes)
    out["Date"] = pd.to_datetime(out["Date"], errors="coerce")
    return out.sort_values(["Date", "Match"], kind="stable", na_position="last").reset_index(drop=True)


def occasions(t: pd.DataFrame, n: int) -> pd.DataFrame:
    """Les `n` meilleures occasions, une par camp."""
    lignes = [{"nom": c["nom"], "adverse": x["nom"], "prix": c["prix"], "juste": c["juste"],
               "avantage": c["avantage"], "Date": r["Date"], "Tournoi": r["Tournoi"],
               "Compétition": r["Compétition"], "ID_MATCH": r["ID_MATCH"]}
              for r in t.to_dict("records")
              for c, x in ((r["a"], r["b"]), (r["b"], r["a"])) if c["occasion"]]
    out = pd.DataFrame(lignes, columns=["nom", "adverse", "prix", "juste", "avantage", "Date",
                                        "Tournoi", "Compétition", "ID_MATCH"])
    return out.sort_values("avantage", ascending=False).head(n)
