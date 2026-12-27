"""Ce que le site signale, et a partir de quand. Sans affichage.

Trois niveaux : « agir » (quelque chose est casse), « surveiller », « ok ».

Les anciennes alertes « winrate sous 48 % » et « serie de defaites » ont
disparu : a une cote moyenne de 2.50 on gagne quatre paris sur dix quand tout
va bien, elles sonnaient donc en permanence. Le resultat se compare desormais
a CE QUI ETAIT ATTENDU de ces paris-la.
"""

from __future__ import annotations

from typing import NamedTuple

import pandas as pd

from affichage import argent, date_courte, nombre, pluriel, pourcent
from calculs import creux, lecture_du_hasard
from config import ALERT_DRAWDOWN_MAX_PCT, ALERT_MATCH_STALE_HOURS

AGIR, SURVEILLER, OK = "agir", "surveiller", "ok"
_ORDRE = {AGIR: 0, SURVEILLER: 1, OK: 2}

#: Age des cotes au-dela duquel on le dit -- et seulement s'il y a des matchs
#: dans les trois heures : pendant la treve, des cotes vieilles sont normales.
COTES_VIEILLES_MIN = 60


class Point(NamedTuple):
    niveau: str
    titre: str
    detail: str


def retards(en_cours: pd.DataFrame, maintenant) -> pd.DataFrame:
    """Les matchs dont l'heure est passee depuis longtemps sans etre regles.

    Une ligne par MATCH : un match porte souvent plusieurs paris.
    """
    if en_cours is None or en_cours.empty:
        return pd.DataFrame(columns=["ID_MATCH", "Match", "Compétition", "Date", "heures"])
    t = en_cours.drop_duplicates("ID_MATCH").copy()
    heures = (pd.Timestamp(maintenant) - pd.to_datetime(t["Date"], errors="coerce"))
    t["heures"] = heures.dt.total_seconds() / 3600
    t = t[t["heures"] >= ALERT_MATCH_STALE_HOURS]
    return t.sort_values("Date", ascending=False, kind="stable")[
        ["ID_MATCH", "Match", "Compétition", "Date", "heures"]].reset_index(drop=True)


def points(paris: pd.DataFrame, en_cours: pd.DataFrame, maintenant, bankroll=None,
           sans_marche: int | None = None, maj_cotes=None,
           matchs_proches: int = 0) -> list[Point]:
    """Tous les points, les plus urgents d'abord. `paris` sort de `preparer`,
    en EUROS : la baisse se compare a la bankroll."""
    out: list[Point] = []
    r = retards(en_cours, maintenant)
    casses = int((r["heures"] > 24).sum())
    if casses:
        out.append(Point(AGIR, f"{pluriel(casses, 'match')} non réglé"
                         f"{'s' if casses > 1 else ''} depuis plus de 24 h",
                         "Le résultat n'est pas remonté : gains et bankroll sont incomplets."))
    if len(r) - casses:
        out.append(Point(SURVEILLER, f"{pluriel(len(r) - casses, 'match')} en attente de résultat",
                         f"Commencé depuis plus de {ALERT_MATCH_STALE_HOURS} h."))
    if not len(r):
        out.append(Point(OK, "Tous les matchs passés sont réglés", ""))
    if sans_marche:
        out.append(Point(SURVEILLER, f"{pluriel(sans_marche, 'match')} dans l'heure sans marché OrbitX",
                         "Impossible de parier dessus tant que le lien n'est pas trouvé."))
    elif sans_marche == 0:
        out.append(Point(OK, "Les matchs de l'heure ont tous leur marché OrbitX", ""))
    if maj_cotes is not None and matchs_proches:
        age = (pd.Timestamp(maintenant) - pd.Timestamp(maj_cotes)).total_seconds() / 60
        if age > COTES_VIEILLES_MIN:
            out.append(Point(AGIR, "Les cotes ne se mettent plus à jour",
                             f"Dernière mise à jour il y a {nombre(age // 60)} h "
                             f"{nombre(age % 60)} min, avec "
                             f"{pluriel(matchs_proches, 'match')} dans les 3 heures."))
        elif age >= 0:
            out.append(Point(OK, "Les cotes sont à jour", f"Il y a {nombre(age)} min."))
    c = creux(paris)
    if c and bankroll:
        part = abs(c["actuel"]) / float(bankroll) * 100
        if part > ALERT_DRAWDOWN_MAX_PCT:
            out.append(Point(SURVEILLER, f"Baisse en cours : {pourcent(part)} de la bankroll",
                             f"{argent(c['actuel'], unites=False)} sous le dernier sommet "
                             f"(seuil {pourcent(ALERT_DRAWDOWN_MAX_PCT, 0)})."))
        else:
            out.append(Point(OK, "Baisse en cours sous le seuil",
                             f"{pourcent(part)} de la bankroll, seuil "
                             f"{pourcent(ALERT_DRAWDOWN_MAX_PCT, 0)}."))
    h = lecture_du_hasard(paris)
    if h:
        titre = {"bas": "Résultat bien en dessous de l'attendu",
                 "haut": "Résultat bien au-dessus de l'attendu",
                 "normal": "Résultat conforme à l'attendu, au hasard près"}[h["etat"]]
        out.append(Point(SURVEILLER if h["etat"] == "bas" else OK, titre, h["phrase"]))
    return sorted(out, key=lambda p: _ORDRE[p.niveau])


def quand(instant, maintenant) -> str:
    """« dans 25 min », « 14:30 », « demain 11:00 », « 3 janv. 11:00 »."""
    t, m = pd.to_datetime(instant, errors="coerce"), pd.Timestamp(maintenant)
    if pd.isna(t):
        return "heure inconnue"
    minutes = (t - m).total_seconds() / 60
    if 0 <= minutes < 60:
        return f"dans {int(minutes)} min"
    heure = t.strftime("%H:%M")
    jours = (t.normalize() - m.normalize()).days
    if jours == 0:
        return heure if minutes >= 0 else f"depuis {heure}"
    return {1: f"demain {heure}", -1: f"hier {heure}"}.get(jours, f"{date_courte(t)} {heure}")
