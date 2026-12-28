"""Ce que montre l'accueil, en nombres. Aucune mise en forme, sauf une regle :

en UNITES, les montants partent deja divises par leur mise. Le navigateur ne
recoit pas un euro qu'il cacherait ensuite -- il n'y a rien a trouver dans la
page quand on montre le site a quelqu'un.
"""

from __future__ import annotations

import logging
import re
from urllib.parse import quote

import pandas as pd

import data
from calculs import preparer, ruban_des_surfaces, synthese
from occasions import occasions, preparer as preparer_les_matchs
from regles import OK, points
from demo import active as demo_active
from utils import now_paris

logger = logging.getLogger(__name__)

RESULTATS, FORME, OCCASIONS = 6, 40, 8


def _nombre(v, decimales: int = 2):
    v = pd.to_numeric(v, errors="coerce")
    return None if pd.isna(v) else round(float(v), decimales)


def _instant(v):
    t = pd.to_datetime(v, errors="coerce")
    return None if pd.isna(t) else t.strftime("%Y-%m-%dT%H:%M")


def _texte(v) -> str:
    return "" if v is None or v != v else str(v)


def decouper(score) -> list[list[int]]:
    """« 6-4 4-6 7-6(5) » -> [[6,4],[4,6],[7,6]]. Un score qu'on ne sait pas
    lire (abandon, texte libre) rend une liste VIDE : il s'affichera tel quel,
    plutot que range de travers."""
    sets = []
    for morceau in _texte(score).replace(",", " ").split():
        m = re.fullmatch(r"(\d{1,2})[-:](\d{1,2})(?:\(\d+\))?", morceau)
        if m is None:
            return []
        sets.append([int(m[1]), int(m[2])])
    return sets


def _camps(match) -> tuple[str, str]:
    a, _, b = _texte(match).partition(" - ")
    return a, b


def _lien(ident) -> str | None:
    """La page du match. Aucun lien sur la base fictive : il menerait nulle part."""
    ident = _texte(ident)
    return None if demo_active() or not ident else f"https://www.flashscore.fr/match/{quote(ident, safe='')}"


def _circuit(v) -> str:
    v = _texte(v)
    return v.upper() if v.lower() in ("atp", "wta") else v


def _journees(d: pd.DataFrame) -> list[dict]:
    """Un point par journee ET par circuit : de quoi dessiner n'importe quelle
    periode, pour l'un ou pour tous, sans rien redemander."""
    if d.empty:
        return []
    jour = d["quand"].dt.normalize()
    surface = d.groupby(jour)["Surface"].agg(
        lambda s: s.value_counts().index[0] if s.notna().any() else "")
    t = d.assign(_j=jour, _k=d["Compétition"].map(_circuit), _v=d["gain"] > 0)
    g = t.groupby(["_j", "_k"]).agg(g=("gain", "sum"), a=("attendu", "sum"), m=("mise", "sum"),
                                    n=("gain", "size"), v=("_v", "sum")).reset_index()
    return [{"j": r._1.strftime("%Y-%m-%d"), "k": r._2, "g": round(float(r.g), 4), "a": round(float(r.a), 4),
             "m": round(float(r.m), 4), "n": int(r.n), "v": int(r.v), "s": str(surface[r._1])}
            for r in g.itertuples()]


def _derniers(d: pd.DataFrame, combien: int) -> pd.DataFrame:
    """Les derniers de CHAQUE circuit, dans l'ordre du temps : filtrer la page
    sur le WTA doit montrer ses six derniers resultats, pas les deux qui
    trainaient parmi les six derniers de tous."""
    if d.empty:
        return d
    rang = d.iloc[::-1].groupby(d["Compétition"].iloc[::-1], sort=False).cumcount()
    return d[rang.reindex(d.index) < combien]


def _en_jeu(p: pd.DataFrame, m: pd.Timestamp, unites: bool) -> list[dict]:
    if p is None or p.empty:
        return []
    p = p.assign(Date=pd.to_datetime(p["Date"], errors="coerce")).sort_values(
        "Date", kind="stable", na_position="last")
    out = []
    for i, r in enumerate(p.to_dict("records")):
        a, b = _camps(r["Match"])
        joueur = _texte(r["player_bet"]) or a
        mise = 1.0 if unites else _nombre(r["Mise"]) or 0.0
        cote, juste = _nombre(r["Cote"], 3), _nombre(r["Prédiction"], 3)
        out.append({
            "id": f"{_texte(r['ID_MATCH'])}-{i}", "lien": _lien(r["ID_MATCH"]), "joueur": joueur, "adverse": b if joueur == a else a,
            "quand": _instant(r["Date"]), "commence": bool(pd.notna(r["Date"]) and r["Date"] <= m),
            "cote": cote, "mise": mise, "possible": round(mise * ((cote or 1) - 1), 2),
            "avantage": round((cote / juste - 1) * 100, 2) if cote and juste else None,
            "tournoi": _texte(r.get("Tournoi")), "circuit": _circuit(r.get("Compétition")),
            "surface": _texte(r.get("Surface"))})
    return out


def _alertes(paris_en_euros, en_cours, m, compte: int, futurs: pd.DataFrame) -> list[dict]:
    try:
        sans_marche = len(data.load_future_matchs_missing_betfair(60))
    except Exception:
        logger.exception("matchs sans marche")
        sans_marche = None
    proches = int((futurs["Date"] <= m + pd.Timedelta(hours=3)).sum()) if len(futurs) else 0
    tous = points(preparer(paris_en_euros), en_cours, m, data._load_bankroll_cached(compte),
                  sans_marche, data.load_odds_latest_maj_time(), proches)
    return [{"niveau": p.niveau, "titre": p.titre, "detail": p.detail} for p in tous if p.niveau != OK]


def accueil(compte: int, saison: str | None = None, unites: bool = False) -> dict:
    m = pd.Timestamp(now_paris())
    saisons = [str(s) for s in data.saisons_disponibles(compte)]
    saison = saison if saison in saisons else (saisons[0] if saisons else None)
    regles = data._prepare_bets_data_cached(compte, True, saison)
    en_cours = data._prepare_bets_data_cached(compte, False, None)
    d, s = preparer(regles, unites), None
    if len(d):
        s = synthese(d)
    try:
        futurs = preparer_les_matchs(data.load_future_matchs())
    except Exception:
        logger.exception("matchs a venir")
        futurs = pd.DataFrame()
    o = occasions(futurs, len(futurs) * 2) if len(futurs) else pd.DataFrame()
    if len(o):
        o = o[o.groupby("Compétition").cumcount() < OCCASIONS]
    return {
        "maintenant": _instant(m), "saison": saison, "saisons": saisons, "unites": unites,
        "bilan": None if s is None else {k: (None if v is None else round(float(v), 4))
                                         for k, v in s.items()},
        "journees": _journees(d),
        "surfaces": [{"s": x["surface"], "debut": x["debut"].strftime("%Y-%m-%d"),
                      "fin": x["fin"].strftime("%Y-%m-%d")} for x in ruban_des_surfaces(d)],
        "forme": [{"match": _texte(r["Match"]), "joueur": _texte(r["player_bet"]),
                   "circuit": _circuit(r.get("Compétition")),
                   "gain": _nombre(r["gain"], 4), "quand": _instant(r["quand"])}
                  for r in _derniers(d, FORME).to_dict("records")],
        "resultats": [{
            "id": f"{_texte(r['ID_MATCH'])}-{i}", "lien": _lien(r["ID_MATCH"]), "camps": list(_camps(r["Match"])),
            "joueur": _texte(r["player_bet"]), "sets": decouper(r["Score"]),
            "score": _texte(r["Score"]), "gain": _nombre(r["gain"], 4), "cote": _nombre(r["Cote"], 3),
            "quand": _instant(r["quand"]), "tournoi": _texte(r.get("Tournoi")),
            "circuit": _circuit(r.get("Compétition"))}
            for i, r in enumerate(_derniers(d, RESULTATS).iloc[::-1].to_dict("records"))],
        "en_jeu": _en_jeu(en_cours, m, unites),
        "occasions": [{
            "id": f"{_texte(r['ID_MATCH'])}-{i}", "lien": _lien(r["ID_MATCH"]), "joueur": _texte(r["nom"]), "adverse": _texte(r["adverse"]),
            "prix": _nombre(r["prix"], 3), "juste": _nombre(r["juste"], 3),
            "avantage": _nombre(r["avantage"]), "quand": _instant(r["Date"]),
            "tournoi": _texte(r["Tournoi"]), "circuit": _circuit(r["Compétition"])}
            for i, r in enumerate(o.to_dict("records"))],
        # Devant quelqu'un, l'etat des machines n'interesse personne -- et une
        # alerte de baisse est ecrite en euros.
        "alertes": [] if unites else _alertes(regles, en_cours, m, compte, futurs),
    }
