"""Un match raconte : ses stats, relevees avec le resultat, et ses points, releves
en direct.

Partout `a` est le premier nom de « A - B ». Une fois le match regle, la base met
le VAINQUEUR en premier, stats comprises (`Get_matchs_result.py`, TeNNetPy) : `w_`
est donc `a`.

Deux regles. Un joueur qu'on ne reconnait pas a coup sur : pas de recit du tout,
plutot que les points de l'un chez l'autre. Un point que le direct a manque : il
manque a l'ecran aussi.
"""

from __future__ import annotations

import logging
import re

import pandas as pd

import live_data
import memoire
from config import BDD_TENNIS
from paris_live import _designe

logger = logging.getLogger(__name__)
_TABLES = {"atp": "men_matchs", "wta": "women_matchs", "doubles": "double_matchs"}
_STATS = ("ace", "df", "svpt", "1stIn", "1stWon", "2ndWon", "SvGms", "bpSaved", "bpFaced")
_RANG = {"0": 0, "15": 1, "30": 2, "40": 3, "A": 4, "AD": 4}


# ── Les stats du resultat ─────────────────────────────────────────────


@memoire.cache_data(ttl=600)
def _ligne(ident: str, table: str) -> dict | None:
    from db_utils.db_utils import read_sql_query

    colonnes = ", ".join(["minutes", "score", "surface", *(f"{c}_{s}" for c in "wl" for s in _STATS)])
    d = read_sql_query(BDD_TENNIS, f"SELECT {colonnes} FROM {table} WHERE ID_MATCH = :id AND match_settled IN (1, 2)",
                       params={"id": ident})
    return None if d is None or d.empty else d.iloc[0].to_dict()


def _n(v) -> int | None:
    v = pd.to_numeric(v, errors="coerce")
    return None if pd.isna(v) else int(v)


def _part(x, sur) -> float | None:
    return round(100 * x / sur, 1) if x is not None and sur else None


def stats(r: dict) -> list[dict]:
    """Ce qui se compare d'un coup d'oeil. `pct` : une part ; sinon un compte.
    `bas` : le plus petit est le meilleur."""
    w, l = ({s: _n(r.get(f"{c}_{s}")) for s in _STATS} for c in "wl")  # noqa: E741

    def secondes(x):
        return x["svpt"] - x["1stIn"] if None not in (x["svpt"], x["1stIn"]) else None

    def gagnes(x):
        return x["1stWon"] + x["2ndWon"] if None not in (x["1stWon"], x["2ndWon"]) else None

    out = []

    def ajouter(nom, a, b, **plus):
        if a is not None and b is not None:
            out.append({"nom": nom, "a": a, "b": b, **plus})

    sa, sb = gagnes(w), gagnes(l)
    if None not in (sa, sb, w["svpt"], l["svpt"]):
        ta, tb = sa + l["svpt"] - sb, sb + w["svpt"] - sa
        if ta > 0 and tb > 0:
            ajouter("Points gagnés", ta, tb)
    ajouter("Aces", w["ace"], l["ace"])
    ajouter("Doubles fautes", w["df"], l["df"], bas=True)
    ajouter("Premières balles", _part(w["1stIn"], w["svpt"]), _part(l["1stIn"], l["svpt"]), pct=True)
    ajouter("Gagnés sur 1re balle", _part(w["1stWon"], w["1stIn"]), _part(l["1stWon"], l["1stIn"]), pct=True)
    ajouter("Gagnés sur 2e balle", _part(w["2ndWon"], secondes(w)), _part(l["2ndWon"], secondes(l)), pct=True)
    if None not in (w["bpFaced"], w["bpSaved"], l["bpFaced"], l["bpSaved"]):
        # Les balles de break de l'un sont celles que l'autre a eu a sauver.
        ba, bb = l["bpFaced"] - l["bpSaved"], w["bpFaced"] - w["bpSaved"]
        ajouter("Breaks", ba, bb, sur=[l["bpFaced"], w["bpFaced"]])
    return out


# ── Les points ────────────────────────────────────────────────────────


def _sets(score) -> list[tuple[int, int]]:
    return [(int(a), int(b)) for a, b in re.findall(r"(\d+)\s*-\s*(\d+)", str(score or ""))]


def _fini(s: tuple[int, int]) -> bool:
    return max(s) >= 6 and abs(s[0] - s[1]) >= 2 or max(s) == 7


def _officiel(score) -> list[tuple[int, int]]:
    """« 6-4 3-6 7-6(5) » : le (5) n'est pas un set."""
    return _sets(re.sub(r"\([^)]*\)", "", str(score or "")))


def _transition(avant, apres, decisif: bool) -> tuple[list[int | None], tuple[int, int] | None]:
    """Qui a gagne les points entre deux releves d'un meme jeu. `None` : un des
    deux, on ne sait lequel."""
    def lire(p):
        a, _, b = str(p or "").partition("-")
        a, b = a.strip().upper(), b.strip().upper()
        if decisif or not (a in _RANG and b in _RANG):
            return (int(a), int(b)) if a.isdigit() and b.isdigit() else None
        return _RANG[a], _RANG[b]

    x, y = avant, lire(apres)
    if y is None or y == x:
        return [], x
    if not decisif and 4 in x and y == (3, 3):  # avantage perdu
        return [1 if x[0] == 4 else 0], y
    da, db = y[0] - x[0], y[1] - x[1]
    if da < 0 or db < 0:
        return [None], y
    if da and db:
        return [None] * (da + db), y
    return [0] * da + [1] * db, y


def recit(points: pd.DataFrame, inverse: bool = False, officiel: list | None = None) -> dict | None:
    """Les jeux, dans l'ordre, et qui a gagne chaque point. `inverse` : la
    source range les joueurs dans l'autre sens."""
    if points is None or points.empty or not {"score", "points"} <= set(points.columns):
        return None
    groupes: list[dict] = []
    for r in points.to_dict("records"):
        s = _sets(r["score"])
        if not s:
            continue
        joues = sum(map(sum, s))
        # Deux flux pour un meme match : celui qui retarde ne fait pas reculer.
        if groupes and joues < groupes[-1]["joues"]:
            continue
        if not groupes or s != groupes[-1]["sets"]:
            groupes.append({"sets": s, "joues": joues, "releves": [], "sert": []})
        g = groupes[-1]
        if not g["releves"] or g["releves"][-1] != r["points"]:
            g["releves"].append(r["points"])
        sert = str(r.get("indicator") or "").replace(" ", "")
        if sert in ("1,0", "0,1"):
            g["sert"].append(int(sert == "0,1"))
        elif str(r.get("server")) in ("0", "1"):
            g["sert"].append(int(r["server"]))
    if officiel:
        off = [(b, a) for a, b in officiel] if inverse else list(officiel)
        # Ce qu'on a RELEVE doit mener au resultat : un set fini est le meme, et
        # personne n'a gagne plus de jeux qu'a la fin. Sinon ce n'est pas ce match,
        # ou pas ce joueur. A verifier AVANT d'ajouter le resultat au bout.
        vus = groupes[-1]["sets"] if groupes else []
        if len([s for s in vus if s != (0, 0)]) > len(off) or any(
                (v != o) if _fini(v) else (v[0] > o[0] or v[1] > o[1]) for v, o in zip(vus, off)):
            return None
        if groupes and sum(map(sum, off)) > groupes[-1]["joues"]:
            groupes.append({"sets": off, "joues": sum(map(sum, off)), "releves": [], "sert": []})

    jeux = []
    for g, suivant in zip(groupes, [*groupes[1:], None]):
        set_, (a, b) = len(g["sets"]), g["sets"][-1]
        if _fini((a, b)):
            continue  # entre deux sets : aucun jeu ne se joue
        decisif, x, suite = (a, b) == (6, 6), (0, 0), []
        for p in g["releves"]:
            gagnes, x = _transition(x, p, decisif)
            suite += gagnes
        qui, manque = None, 0
        if suivant:
            avant, apres = ([sum(s[i] for s in y["sets"]) for i in (0, 1)] for y in (g, suivant))
            d = (apres[0] - avant[0], apres[1] - avant[1])
            qui = {(1, 0): 0, (0, 1): 1}.get(d)
            manque = max(0, sum(d) - 1)
        if qui is not None:
            suite.append(qui)
        jeux.append({"set": set_, "avant": [a, b], "sert": round(sum(g["sert"]) / len(g["sert"])) if g["sert"] else None,
                     "qui": qui, "points": suite, "decisif": decisif, "manque": manque})
    if not jeux:
        return None
    _engagements(jeux)
    if inverse:
        for j in jeux:
            j["avant"].reverse()
            for k in ("qui", "sert"):
                j[k] = None if j[k] is None else 1 - j[k]
            j["points"] = [None if p is None else 1 - p for p in j["points"]]
    for j in jeux:
        j["break"] = None not in (j["qui"], j["sert"]) and j["qui"] != j["sert"] and not j["decisif"]
    releves, tous = len(jeux), len(jeux) + sum(j["manque"] for j in jeux) + sum(jeux[0]["avant"])
    if releves < 0.5 * tous:
        return None  # la moitie du match manque : ce n'est plus un recit
    return {"jeux": jeux, "releves": releves, "tous": tous}


def _engagements(jeux: list[dict]) -> None:
    """On sert un jeu sur deux : le releve se verifie, et se complete, tout seul.
    S'il se contredit, personne ne sert -- plutot qu'un break invente."""
    rang, vus = 0, []
    for j in jeux:
        j["_r"] = rang
        rang += 1 + j["manque"]
        if j["sert"] is not None and not j["decisif"]:
            vus.append((j["sert"] + j["_r"]) % 2)
    premier = round(sum(vus) / len(vus)) if vus else 0
    sur = len(vus) >= 3 and sum(v == premier for v in vus) >= 0.85 * len(vus)
    for j in jeux:
        j["sert"] = (premier + j.pop("_r")) % 2 if sur and not j["decisif"] else None


def _sens(a: str, b: str, p1, p2) -> bool | None:
    """La source range-t-elle les joueurs a l'envers ? `None` : on ne sait pas."""
    def est(nom, participant):
        n, p = str(nom or "").split("/"), str(participant or "").split("/")
        return len(n) == len(p) and (all(_designe(x, y) for x, y in zip(n, p))
                                     or all(_designe(x, y) for x, y in zip(n, reversed(p))))

    droit, envers = est(a, p1) and est(b, p2), est(a, p2) and est(b, p1)
    return None if droit == envers else envers


@memoire.cache_data(ttl=60)
def _evenements(ident: str) -> list[dict]:
    from db_utils.db_utils import read_sql_query

    d = read_sql_query(live_data.SCHEMA, "SELECT event_id, participant1, participant2 FROM live_matches WHERE ID_MATCH = :id",
                       params={"id": ident})
    return [] if d is None or d.empty else d.drop_duplicates("event_id").to_dict("records")


def _releves(ids: str) -> pd.DataFrame:
    """Les points gardes ; a defaut, pour un match du jour, la serie du direct."""
    p = live_data.charger_points(ids)
    if p is not None and not p.empty:
        return p
    s = live_data.charger_serie(ids)
    return pd.DataFrame() if s is None else s


def raconter(ident: str, circuit: str, camps: tuple[str, str], ids: str = "") -> dict:
    """Tout ce qu'on sait du match. Une source muette n'empeche pas l'autre."""
    table, dit = _TABLES.get(circuit.strip().lower()), {"minutes": None, "stats": [], "recit": None}
    officiel = None
    try:
        r = _ligne(ident, table) if table and ident else None
        if r:
            dit["minutes"], dit["stats"] = _n(r["minutes"]) or None, stats(r)
            officiel = _officiel(r["score"])
    except Exception:
        logger.exception("stats du match")
    try:
        ev = _evenements(ident) if ident else []
        a, b = camps
        sens = {_sens(a, b, e["participant1"], e["participant2"]) for e in ev}
        if ev and len(sens) == 1 and None not in sens:
            dit["recit"] = recit(_releves(",".join(str(e["event_id"]) for e in ev)), sens.pop(), officiel)
    except Exception:
        logger.exception("points du match")
    return dit
