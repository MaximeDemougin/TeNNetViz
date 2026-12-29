"""Un circuit de tennis INVENTE, qui repond aux memes requetes que la base.

`lire()` a la signature de `db_utils.read_sql_query` et rend les memes
colonnes : tout le reste du site -- calculs, mises en page, garde-fous --
tourne donc a l'identique sur ces donnees. C'est ce qui permet d'ouvrir le
site sans acces a la base, de le montrer, et de le tester de bout en bout.

RIEN ICI N'EST VRAI : ni les joueurs, ni les tournois, ni les paris. Le
depot est public ; aucune mise, aucun resultat, aucune prediction de la
production n'y entre.

`TENNETVIZ_DEMO_DEBUT=3` rejoue le premier jour d'une saison : les trois
derniers matchs regles passent dans la saison SUIVANTE, comme la vraie base le
fait fin decembre.

Les dates sont calculees par rapport a MAINTENANT : il y a toujours une
saison bien remplie, des paris en cours et des matchs en direct.
"""

from __future__ import annotations

import os
import re
import time
from datetime import timedelta
from functools import lru_cache

import numpy as np
import pandas as pd

from utils import now_paris

GRAINE = 18

_PRENOMS_H = (
    "Adrien Basile Cosimo Dorian Emeric Florin Gaspard Hadrien Ivo Joris Klaus "
    "Lorenz Matteus Nils Orso Pavle Quentin Radu Silvan Tibor Ugo Valerio Wim "
    "Yanis Zoran Anselm Bastien Corentin Dragan Elio"
).split()
_PRENOMS_F = (
    "Alba Brune Clelia Dorine Elina Fanny Greta Heloise Irina Jana Katia Livia "
    "Mirela Nadia Oriane Petra Rosalie Selma Tamara Ulla Vesna Wanda Yara Zelie "
    "Agathe Bianka Celina Daria Edita Flora"
).split()
_NOMS = (
    "Abremont Belcastel Corvano Dravik Estenberg Falcoz Gramanti Hollenbeck "
    "Istrane Jaronek Kelvander Lombrac Mirasco Novarel Ostrelic Pravenne "
    "Quintavel Rosmark Sandoval-Rey Tarnowick Ullmarck Valsery Wexlund Ystad "
    "Zarembo Aldovar Brennick Castermane Dolvec Ferrandis"
).split()

#: Le calendrier : (mois de debut, mois de fin, surface, villes). Il suit la
#: vraie logique d'une saison -- dur, terre, gazon, dur, salle -- parce que
#: c'est elle que le ruban des surfaces donne a lire.
_BLOCS = (
    ((1, 1), (1, 17), "Hard", ("Aubrive", "Port-Selve", "Kelmora")),
    ((1, 18), (2, 1), "Hard", ("Grand Chelem d'Océanie",)),
    ((2, 2), (4, 5), "Hard", ("Dorval", "Santa Lira", "Marquèze", "Valmer")),
    ((4, 6), (5, 23), "Clay", ("Monteluce", "Barriga", "Roccaverde", "Estrela")),
    ((5, 24), (6, 7), "Clay", ("Grand Chelem de la Terre",)),
    ((6, 8), (6, 27), "Grass", ("Halden", "Queensmere", "Eastwick")),
    ((6, 28), (7, 12), "Grass", ("Grand Chelem du Gazon",)),
    ((7, 13), (7, 26), "Clay", ("Bastadt", "Gstern", "Kitzdorf")),
    ((7, 27), (8, 29), "Hard", ("Laurentides", "Cincinnatus", "Winslow")),
    ((8, 30), (9, 13), "Hard", ("Grand Chelem des Baies",)),
    ((9, 14), (11, 15), "Hard", ("Chengtai", "Tokiwa", "Vienheim", "Bercourt")),
    ((11, 16), (12, 31), "Hard", ("Yokoshima", "Noumara", "Limoreau")),
)
_TOURS = ("R64", "R32", "R16", "QF", "SF", "F")
_POIDS_TOURS = (0.30, 0.30, 0.20, 0.11, 0.06, 0.03)


def _joueurs(prenoms, decalage: int) -> list[str]:
    n = len(_NOMS)
    return [
        f"{_NOMS[(i * 7 + decalage) % n]} {prenoms[(i * 11) % len(prenoms)][0]}."
        for i in range(n)
    ] + [
        f"{_NOMS[(i * 13 + decalage + 3) % n]} {prenoms[(i * 17 + 5) % len(prenoms)][0]}."
        for i in range(n)
    ]


HOMMES = list(dict.fromkeys(_joueurs(_PRENOMS_H, 0)))
FEMMES = list(dict.fromkeys(_joueurs(_PRENOMS_F, 1)))


def _bloc(jour: pd.Timestamp):
    cle = (jour.month, jour.day)
    for debut, fin, surface, villes in _BLOCS:
        if debut <= cle <= fin:
            return surface, villes
    return "Hard", ("Limoreau",)


def _niveau(rng, compet: str, tournoi: str) -> str:
    if tournoi.startswith("Grand Chelem"):
        return "G"
    if compet == "wta":
        return str(rng.choice(["I", "P", "PM", "C"], p=[0.34, 0.28, 0.2, 0.18]))
    return str(rng.choice(["A", "M", "C"], p=[0.38, 0.17, 0.45]))


def _score(rng) -> str:
    def _set():
        perdant = int(rng.choice([0, 1, 2, 3, 4, 5, 6], p=[.03, .08, .15, .24, .27, .08, .15]))
        return f"{7 if perdant >= 5 else 6}-{perdant}"

    sets = [_set(), _set()]
    if rng.random() < 0.36:
        g, p = _set().split("-")
        sets.insert(1, f"{p}-{g}")
    return " ".join(sets)


def _tirer_match(rng, jour: pd.Timestamp, k: int) -> dict:
    """Un match : ses joueurs, sa vraie probabilite, l'avis du modele, le prix."""
    surface, villes = _bloc(jour)
    ville = str(rng.choice(villes))
    compet = str(rng.choice(["atp", "wta", "doubles"], p=[0.45, 0.38, 0.17]))
    vivier = {"atp": HOMMES, "wta": FEMMES, "doubles": HOMMES + FEMMES}[compet]
    if compet == "doubles":
        # Quatre joueurs du MEME circuit : on ne melange pas hommes et femmes.
        vivier = HOMMES if rng.random() < 0.55 else FEMMES
        a, b, c, d = rng.choice(vivier, 4, replace=False)
        dom, ext = f"{a}/{b}", f"{c}/{d}"
    else:
        dom, ext = (str(x) for x in rng.choice(vivier, 2, replace=False))
    vraie = float(np.clip(rng.beta(2.4, 2.4), 0.13, 0.87))
    logit = np.log(vraie / (1 - vraie))
    modele = 1 / (1 + np.exp(-(logit + rng.normal(0, 0.07))))
    marche = 1 / (1 + np.exp(-(logit + rng.normal(0, 0.105))))
    return {
        "ID_MATCH": f"dm{k:06d}",
        "ID_TENNET": None if compet == "doubles" else 500000 + k,
        "tourney_name": ville if ville.startswith("Grand") else f"Open de {ville}",
        "tourney_level": _niveau(rng, compet, ville),
        "round": str(rng.choice(_TOURS, p=_POIDS_TOURS)),
        "surface": surface,
        "tourney_date": jour,
        "compet": compet,
        "dom": dom,
        "ext": ext,
        "p_vraie": vraie,
        "p_modele": float(modele),
        "p_marche": float(marche),
    }


def _paris_du_match(rng, m: dict, bankroll: float, ident: int) -> list[dict]:
    """Les ordres apparies sur un match, tels que la table `Bet` les porte.

    Le robot LAYE le runner dont le prix est trop court : c'est parier sur
    son adversaire. `bet` nomme le runner laye (0 = domicile, 1 = exterieur).
    """
    cote_dom, cote_ext = 0.985 / m["p_marche"], 0.985 / (1 - m["p_marche"])
    avantage_dom = m["p_modele"] * ((cote_dom - 1) * 0.97 + 1) - 1
    avantage_ext = (1 - m["p_modele"]) * ((cote_ext - 1) * 0.97 + 1) - 1
    if max(avantage_dom, avantage_ext) < 0.015:
        return []
    sur_dom = avantage_dom >= avantage_ext
    cote = cote_dom if sur_dom else cote_ext
    if not 1.25 <= cote <= 6.5:
        return []
    juste = 1 / (m["p_modele"] if sur_dom else 1 - m["p_modele"])
    mise_totale = bankroll * 0.004 * float(rng.uniform(0.7, 1.3))
    morceaux = int(rng.choice([1, 2, 3], p=[0.55, 0.3, 0.15]))
    lignes = []
    for part in rng.dirichlet(np.ones(morceaux) * 4):
        prise = cote * float(rng.uniform(0.995, 1.01))
        dos = rng.random() < 0.08
        avant = float(rng.gamma(2.0, 70.0))
        lignes.append({
            "ID_BET": ident + len(lignes),
            "ID_USER": 1,
            "ID_MATCH": m["ID_MATCH"],
            "ID_MARKET": f"1.{m['ID_MATCH'][2:]}",
            "side_back_lay": "back" if dos else "lay",
            # back : le runner joue ; lay : son adversaire.
            "bet": (0 if sur_dom else 1) if dos else (1 if sur_dom else 0),
            "bet_libelle": (m["dom"] if sur_dom else m["ext"]) if dos
            else (m["ext"] if sur_dom else m["dom"]),
            "odds": round(prise if dos else 1 / (prise - 1) + 1, 3),
            "stake": round(float(part) * mise_totale, 2),
            "created_at": m["tourney_date"] - timedelta(minutes=avant),
            "delta_time_min": round(avant, 1),
            "status": 1,
            "pred": round(juste, 3),
        })
    return lignes


@lru_cache(maxsize=1)
def _monde(jour_de_reference: str) -> dict:
    """Toutes les tables, tirees une fois par jour avec une graine fixe."""
    rng = np.random.default_rng(GRAINE)
    maintenant = pd.Timestamp(jour_de_reference)
    aujourdhui = maintenant.normalize()
    regles, k, ident = [], 0, 1
    bankroll = 4200.0
    debut = pd.Timestamp(aujourdhui.year - 1, 1, 2)
    for jour in pd.date_range(debut, aujourdhui, freq="D"):
        # Decembre est creux, l'annee precedente jouait moins.
        rythme = 9.0 if jour.year == aujourdhui.year else 6.0
        if (jour.month, jour.day) >= (12, 1):
            rythme *= 0.45
        for _ in range(int(rng.poisson(rythme))):
            k += 1
            heure = jour + timedelta(minutes=int(rng.integers(9 * 12, 22 * 12)) * 5)
            m = _tirer_match(rng, heure, k)
            paris = _paris_du_match(rng, m, bankroll, ident)
            if heure > maintenant - timedelta(hours=2) or not paris:
                continue
            ident += len(paris)
            dom_gagne = rng.random() < m["p_vraie"]
            m["match_settled"] = 1 if dom_gagne else 2
            m["winner_name"] = m["dom"] if dom_gagne else m["ext"]
            m["loser_name"] = m["ext"] if dom_gagne else m["dom"]
            p_v = m["p_modele"] if dom_gagne else 1 - m["p_modele"]
            m["score"] = _score(rng)
            for p in paris:
                regles.append({
                    **p,
                    **_colonnes_match(m),
                    "score": m["score"],
                    "saison": str(jour.year),
                    "winner_pred": round(1 / p_v, 3),
                    "loser_pred": round(1 / (1 - p_v), 3),
                })

    neufs = int(os.getenv("TENNETVIZ_DEMO_DEBUT", "0") or 0)
    if neufs:
        suivants = list(dict.fromkeys(p["ID_MATCH"] for p in regles))[-neufs:]
        for p in regles:
            if p["ID_MATCH"] in suivants:
                p["saison"] = str(aujourdhui.year + 1)

    # Les matchs a venir : une cinquantaine, dont une partie deja pariee.
    a_venir, en_cours = [], []
    for i in range(64):
        k += 1
        heure = (maintenant + timedelta(minutes=20 + 31 * i)).round("5min")
        if heure.hour < 9:
            heure += timedelta(hours=9)
        m = _tirer_match(rng, heure, k)
        m |= {"match_settled": 0, "winner_name": m["dom"], "loser_name": m["ext"]}
        a_venir.append(m)
        if i < 38:
            paris = _paris_du_match(rng, m, bankroll, ident)
            ident += len(paris)
            en_cours += [{**p, **_colonnes_match(m), **_predictions(m)} for p in paris]
    direct = []
    for i in range(7):
        k += 1
        heure = (maintenant - timedelta(minutes=15 + 21 * i)).round("5min")
        m = _tirer_match(rng, heure, k)
        while m["compet"] == "doubles":
            m = _tirer_match(rng, heure, k)
        m |= {"match_settled": 0, "winner_name": m["dom"], "loser_name": m["ext"]}
        direct.append(m)
        if i < 5:
            paris = _paris_du_match(rng, m, bankroll, ident)
            ident += len(paris)
            en_cours += [{**p, **_colonnes_match(m), **_predictions(m)} for p in paris]
    return {
        "regles": pd.DataFrame(regles),
        "en_cours": pd.DataFrame(en_cours),
        "a_venir": a_venir,
        "direct": direct,
        "maintenant": maintenant,
    }


def _colonnes_match(m: dict) -> dict:
    return {
        c: m[c]
        for c in ("tourney_name", "tourney_level", "winner_name", "loser_name",
                  "round", "surface", "match_settled", "tourney_date", "compet",
                  "ID_TENNET")
    } | {"is_ratio_odds_W": 0, "is_ratio_odds_L": 0,
         "doubles": int(m["compet"] == "doubles")}


def _predictions(m: dict) -> dict:
    return {"winner_pred": round(1 / m["p_modele"], 3),
            "loser_pred": round(1 / (1 - m["p_modele"]), 3)}


def _reference() -> str:
    # L'heure ronde : le monde reste le meme d'un clic a l'autre, et avance
    # quand meme au fil de la journee.
    return str(pd.Timestamp(now_paris()).floor("h"))


def monde() -> dict:
    return _monde(_reference())


# ── Les cotes, a venir et en direct ───────────────────────────────────


def _carnet(m: dict, rng) -> dict:
    """Un carnet a trois niveaux par joueur, comme `WS_odds`."""
    out = {}
    for cote, p in (("home", m["p_marche"]), ("away", 1 - m["p_marche"])):
        juste = 1 / p
        pas = 0.01 if juste < 2 else (0.02 if juste < 3 else 0.05 if juste < 4 else 0.1)
        for i, suffixe in enumerate(("", "_1", "_2")):
            out[f"{cote}_back{suffixe}"] = round(max(1.01, juste - pas * (i + 1)), 2)
            out[f"{cote}_lay{suffixe}"] = round(juste + pas * (i + 1), 2)
            out[f"{cote}_back{suffixe}_size"] = round(float(rng.gamma(2, 180)), 0)
            out[f"{cote}_lay{suffixe}_size"] = round(float(rng.gamma(2, 150)), 0)
    return out


def _matchs_a_venir() -> pd.DataFrame:
    w = monde()
    rng = np.random.default_rng(GRAINE + 1)
    lignes = []
    for i, m in enumerate(w["a_venir"]):
        ws = i < 30
        lignes.append({
            **{c: m[c] for c in ("tourney_name", "tourney_level", "winner_name",
                                 "loser_name", "round", "surface", "tourney_date",
                                 "compet", "ID_MATCH", "ID_TENNET")},
            **_predictions(m),
            "doubles": int(m["compet"] == "doubles"),
            "odds_lien": "",
            "max_odds1": round(0.985 / m["p_marche"], 2),
            "max_odds2": round(0.985 / (1 - m["p_marche"]), 2),
            "w_odds_source": "WS_odds.home_back" if ws else "odds.MaxW",
            "l_odds_source": "WS_odds.away_back" if ws else "odds.MaxL",
            "odds_maj": w["maintenant"] - timedelta(minutes=float(rng.uniform(0, 14))),
        })
    # Comme la vraie requete : un match commence n'est plus « a venir ».
    t = pd.DataFrame(lignes)
    return t[t["tourney_date"] > pd.Timestamp(now_paris())].reset_index(drop=True)


def _suivi_ws() -> pd.DataFrame:
    w = monde()
    rng = np.random.default_rng(GRAINE + 2)
    lignes = []
    maintenant = pd.Timestamp(now_paris())
    for i, m in enumerate([*w["direct"], *w["a_venir"][:22]]):
        lignes.append({
            "id": i, "ID_MATCH": m["ID_MATCH"], "ID_MARKET": f"1.{m['ID_MATCH'][2:]}",
            "created_at": m["tourney_date"] - timedelta(hours=9),
            "updated_at": maintenant - timedelta(seconds=float(rng.gamma(2, 25))),
            "status": "OPEN", "inplay": int(m["tourney_date"] <= maintenant),
            "n_updates": int(rng.integers(40, 4000)),
            "ws_winner_name": m["dom"], "ws_loser_name": m["ext"],
            **_carnet(m, rng),
            "pred_w_used": round(1 / m["p_modele"], 3),
            "pred_l_used": round(1 / (1 - m["p_modele"]), 3),
            **{c: m[c] for c in ("compet", "tourney_name", "round", "surface",
                                 "tourney_date", "match_settled", "winner_name",
                                 "loser_name")},
        })
    return pd.DataFrame(lignes)


# ── Le direct ─────────────────────────────────────────────────────────

_PTS = ("0", "15", "30", "40")


@lru_cache(maxsize=1)
def _series_du_direct(reference: str) -> dict:
    """Une histoire par match en direct : points, scores, prix.

    Le prix suit la probabilite de gagner, deplacee par chaque jeu : une
    courbe qui bouge sans que le score change ne ressemblerait a rien.
    """
    w = _monde(reference)
    rng = np.random.default_rng(GRAINE + 3)
    base = pd.Timestamp(reference)
    out = {}
    for i, m in enumerate(w["direct"]):
        fini = i >= 5
        t = m["tourney_date"]
        jeux, sets, points, serveur = [0, 0], [], [0, 0], int(rng.integers(0, 2))
        logit = np.log(m["p_vraie"] / (1 - m["p_vraie"]))
        releves, jeu, chrono = [], 0, []
        while t < base + timedelta(minutes=59):
            t += timedelta(seconds=float(rng.uniform(45, 95)))
            p_pt = 1 / (1 + np.exp(-(0.18 * logit + (0.42 if serveur == 0 else -0.42))))
            points[0 if rng.random() < p_pt else 1] += 1
            if max(points) >= 4 and abs(points[0] - points[1]) >= 2:
                g = int(points[1] > points[0])
                jeux[g] += 1
                jeu += 1
                casse = g != serveur
                chrono.append({"jeu": jeu, "serveur": serveur, "break": casse})
                logit += (0.55 if casse else 0.12) * (1 if g == 0 else -1)
                points, serveur = [0, 0], 1 - serveur
                if max(jeux) >= 6 and (abs(jeux[0] - jeux[1]) >= 2 or max(jeux) == 7):
                    sets.append(tuple(jeux))
                    logit += 0.7 * (1 if jeux[0] > jeux[1] else -1)
                    jeux = [0, 0]
            gagnes = [sum(a > b for a, b in sets), sum(b > a for a, b in sets)]
            p = float(np.clip(1 / (1 + np.exp(-logit)), 0.03, 0.97))
            a, b = points
            if a >= 3 and b >= 3:
                pts = "40-40" if a == b else ("A-40" if a > b else "40-A")
            else:
                pts = f"{_PTS[min(a, 3)]}-{_PTS[min(b, 3)]}"
            score = ",".join(f"{x}-{y}" for x, y in [*sets, tuple(jeux)])
            termine = max(gagnes) == 2
            if termine:
                score = ",".join(f"{x}-{y}" for x, y in sets)
            releves.append({
                "ts": _epoch(t), "score": score, "points": pts, "server": str(serveur),
                "back_odds_a": round(max(1.01, 1 / p * 0.985), 2),
                "lay_odds_a": round(1 / p * 1.015 + 0.01, 2),
                "back_odds_b": round(max(1.01, 1 / (1 - p) * 0.985), 2),
                "lay_odds_b": round(1 / (1 - p) * 1.015 + 0.01, 2),
                "book_odds_a": round(max(1.01, 0.95 / p), 2),
                "book_odds_b": round(max(1.01, 0.95 / (1 - p)), 2),
                "chrono": list(chrono), "fini": termine,
            })
            if termine:
                break
        # Les deux derniers matchs de la liste sont ceux qu'on veut FINIS.
        out[f"91{i:05d}"] = {"m": m, "releves": releves, "force_fini": fini}
    return out


def _epoch(instant: pd.Timestamp) -> float:
    """Heure de Paris sans fuseau -> secondes, comme la collecte les ecrit."""
    return pd.Timestamp(instant).tz_localize("Europe/Paris", nonexistent="shift_forward",
                                             ambiguous=True).timestamp()


def _jusqu_ici(reference: str) -> dict:
    maintenant = time.time()
    out = {}
    for ident, d in _series_du_direct(reference).items():
        vus = [r for r in d["releves"] if d["force_fini"] or r["ts"] <= maintenant]
        if vus:
            out[ident] = {**d, "releves": vus}
    return out


def _direct_maintenant() -> pd.DataFrame:
    maintenant = time.time()
    lignes = []
    for i, (ident, d) in enumerate(_jusqu_ici(_reference()).items()):
        m, r = d["m"], d["releves"][-1]
        fini = d["force_fini"] or r["fini"]
        lignes.append({
            "event_id": ident, "id_market": f"1.{m['ID_MATCH'][2:]}",
            "participant1": m["dom"], "participant2": m["ext"],
            "league": m["tourney_name"], "tour_type": m["compet"],
            "score": r["score"], "points": r["points"], "server": r["server"],
            "status": "Finished" if fini else "InPlay",
            "start_timestamp": _epoch(m["tourney_date"]),
            **{c: (np.nan if fini else r[c]) for c in
               ("back_odds_a", "lay_odds_a", "back_odds_b", "lay_odds_b",
                "book_odds_a", "book_odds_b")},
            "age_score_s": 4.0 + 3 * i, "age_exchange_s": 6.0 + 2 * i,
            "age_books_s": 40.0, "age_books_flux_s": 35.0,
            "age_stats_s": 20.0 if i != 3 else 900.0,
            "aces_a": 3 + i, "aces_b": 1 + i,
            "doubles_fautes_a": 1, "doubles_fautes_b": 2,
            "pct_1er_service_a": 64, "pct_1er_service_b": 58,
            "pct_conversion_bp_a": 40, "pct_conversion_bp_b": 33,
            "chronologie": __import__("json").dumps(r["chrono"]),
            "updated_ts": maintenant - 3,
        })
    return pd.DataFrame(lignes)


def _series_live(idents: list[str]) -> pd.DataFrame:
    lignes = []
    for ident, d in _jusqu_ici(_reference()).items():
        if ident not in idents:
            continue
        for r in d["releves"]:
            lignes.append({"event_id": ident,
                           **{c: v for c, v in r.items() if c not in ("chrono", "fini")}})
    df = pd.DataFrame(lignes)
    return df.sort_values("ts").reset_index(drop=True) if len(df) else df


def _bilan_collecte() -> pd.DataFrame:
    rng = np.random.default_rng(GRAINE + 4)
    fin = pd.Timestamp(now_paris()).normalize()
    lignes = []
    for i, jour in enumerate(pd.date_range(fin - timedelta(days=13), fin, freq="D")):
        marches = int(rng.integers(38, 90))
        taux = float(np.clip(0.86 + 0.008 * i + rng.normal(0, 0.02), 0, 0.99))
        communs = int(rng.integers(700, 1500))
        coherence = float(np.clip(0.93 + rng.normal(0.01, 0.015), 0, 1))
        trou = float(np.clip(0.09 - 0.004 * i + rng.normal(0, 0.01), 0.005, 1))
        lignes.append({
            "id": i, "day": jour.date(), "n_markets": marches,
            "n_matched": round(marches * taux), "match_rate": round(taux, 4),
            "n_pbp_common": communs, "n_pbp_ok": round(communs * coherence),
            "pbp_coherence": round(coherence, 4),
            "gap_seconds": trou * 4e5, "inplay_seconds": 4e5,
            "gap_ratio": round(trou, 4), "n_inversions": 0.0,
            "api_calls": int(rng.integers(28000, 39000)),
        })
    return pd.DataFrame(lignes)


def _matchs_collectes() -> pd.DataFrame:
    lignes = []
    for i, (ident, d) in enumerate(_jusqu_ici(_reference()).items()):
        m = d["m"]
        lignes.append({
            "id": i, "day": m["tourney_date"].date(), "event_id": ident,
            "match_id": f"r-{ident}", "id_market": f"1.{m['ID_MATCH'][2:]}",
            "ID_MATCH": m["ID_MATCH"], "participant1": m["dom"],
            "participant2": m["ext"], "p1_is_home": 1.0,
            "league": m["tourney_name"], "tour_type": m["compet"],
            "start_ts": _epoch(m["tourney_date"]), "matched": 1, "ambiguous_market": 0,
        })
    vus = monde()["regles"].drop_duplicates("ID_MATCH")
    vus = vus[vus["compet"] != "doubles"].tail(60)
    for j, (_, r) in enumerate(vus.iterrows()):
        lignes.append({
            "id": 100 + j, "day": r["tourney_date"].date(), "event_id": f"80{j:05d}",
            "match_id": f"r-80{j:05d}", "id_market": None if j % 5 == 0 else r["ID_MARKET"],
            "ID_MATCH": r["ID_MATCH"], "participant1": r["winner_name"],
            "participant2": r["loser_name"], "p1_is_home": 1.0,
            "league": r["tourney_name"], "tour_type": r["compet"],
            "start_ts": _epoch(r["tourney_date"]), "matched": int(j % 5 != 0),
            "ambiguous_market": 0,
        })
    return pd.DataFrame(lignes).sort_values(["day", "start_ts"], ascending=False)


# ── Un match raconte ──────────────────────────────────────────────────


@lru_cache(maxsize=512)
def _match_joue(ident: str) -> dict | None:
    """Les points et les stats d'un match regle, tires pour tomber JUSTE sur son
    score : le recit d'un 6-4 6-3 doit finir a 6-4 6-3."""
    r = monde()["regles"]
    r = r[r["ID_MATCH"] == ident]
    if r.empty:
        return None
    r = r.iloc[0]
    rng = np.random.default_rng(int(ident[2:]))
    st = {c: dict.fromkeys(("ace", "df", "svpt", "1stIn", "1stWon", "2ndWon", "SvGms", "bpSaved", "bpFaced"), 0) for c in (0, 1)}
    t, sert, finis, releves = _epoch(r["tourney_date"]), int(rng.integers(0, 2)), [], []

    def noter(jeux, pts):
        nonlocal t
        t += float(rng.uniform(22, 48))
        releves.append({"recv_ts": t, "score": ",".join(f"{a}-{b}" for a, b in [*finis, jeux]), "points": pts,
                        "indicator": "1,0" if sert == 0 else "0,1", "status": "InPlay"})

    for a, b in [tuple(int(x) for x in s.split("-")) for s in str(r["score"]).split()]:
        # Qui gagne chaque jeu : le dernier au vainqueur du set, le reste melange
        # sans jamais finir le set trop tot. De plusieurs ordres, celui ou l'on
        # garde le plus souvent son service.
        dernier, essais = int(b > a), []
        while len(essais) < 14:
            suite = [0] * a + [1] * b
            suite.remove(dernier)
            rng.shuffle(suite)
            x = [0, 0]
            for g in suite:
                x[g] += 1
                if max(x) >= 6 and abs(x[0] - x[1]) >= 2:
                    break
            else:
                essais.append((sum(g == (sert + k) % 2 for k, g in enumerate([*suite, dernier])), suite))
        suite = max(essais, key=lambda e: e[0])[1]
        jeux = [0, 0]
        for g in [*suite, dernier]:
            decisif = jeux == [6, 6]
            while True:  # des points tires au sort jusqu'a donner le jeu au bon joueur
                p, pts = [0, 0], []
                pour = 0.63 if g == sert else 0.4
                while not (max(p) >= (7 if decisif else 4) and abs(p[0] - p[1]) >= 2):
                    q = sert if rng.random() < pour else 1 - sert
                    p[q] += 1
                    pts.append(q)
                if p[g] > p[1 - g]:
                    break
            noter(tuple(jeux), "0-0")
            p = [0, 0]
            for q in pts:
                if not decisif:
                    e = st[sert]
                    # Une balle de break : le relanceur est a un point du jeu.
                    if p[1 - sert] >= 3 and p[1 - sert] > p[sert]:
                        e["bpFaced"] += 1
                        e["bpSaved"] += int(q == sert)
                    premiere = rng.random() < 0.62
                    e["svpt"] += 1
                    e["1stIn"] += int(premiere)
                    if q == sert:
                        e["1stWon" if premiere else "2ndWon"] += 1
                        e["ace"] += int(premiere and rng.random() < 0.11)
                    elif not premiere:
                        e["df"] += int(rng.random() < 0.2)
                p[q] += 1
                if max(p) >= (7 if decisif else 4) and abs(p[0] - p[1]) >= 2:
                    break
                if decisif:
                    noter(tuple(jeux), f"{p[0]}-{p[1]}")
                elif min(p) >= 3:
                    noter(tuple(jeux), "40-40" if p[0] == p[1] else "A-40" if p[0] > p[1] else "40-A")
                else:
                    noter(tuple(jeux), f"{_PTS[p[0]]}-{_PTS[p[1]]}")
            st[sert]["SvGms"] += int(not decisif)
            jeux[g] += 1
            sert = 1 - sert
        finis.append(tuple(jeux))
    releves.append({**releves[-1], "recv_ts": t + 5, "score": ",".join(f"{a}-{b}" for a, b in finis), "points": "0-0"})
    return {"points": releves, "minutes": int((t - releves[0]["recv_ts"]) / 60), "score": r["score"],
            "surface": r["surface"], **{f"{c}_{k}": v for i, c in enumerate("wl") for k, v in st[i].items()}}


def _collecte_de(ident: str) -> pd.DataFrame:
    m = _matchs_collectes()
    return m[m["ID_MATCH"] == ident]


def _points_gardes(idents: list[str]) -> pd.DataFrame:
    """Les points d'un match passe, s'il fait partie des matchs collectes."""
    m = _matchs_collectes()
    lignes = []
    for e, i in m[m["event_id"].isin(idents)][["event_id", "ID_MATCH"]].itertuples(index=False):
        d = _match_joue(i)
        lignes += [{"event_id": e, **p} for p in d["points"]] if d else []
    return pd.DataFrame(lignes)


# ── L'aiguillage ──────────────────────────────────────────────────────


def _features(params) -> pd.DataFrame:
    rng = np.random.default_rng(abs(hash(str((params or {}).get("match_id")))) % 2**32)
    stats = ("elo", "elo_surface", "age", "rank", "fatigue_7j", "forme_10",
             "pct_1er_service", "pct_retour", "h2h", "repos_jours")
    ligne = {"ID_MATCH": (params or {}).get("match_id")}
    for s in stats:
        ligne[f"winner_{s}"] = round(float(rng.normal(50, 12)), 2)
        ligne[f"loser_{s}"] = round(float(rng.normal(50, 12)), 2)
    return pd.DataFrame([ligne])


def _un_match(ident) -> dict | None:
    w = monde()
    return next((m for m in [*w["a_venir"], *w["direct"]]
                 if m["ID_MATCH"] == str(ident)), None)


def lire(schema: str, query: str, params: dict | None = None) -> pd.DataFrame:
    """La reponse fictive a une requete du site, reconnue a ses tables."""
    q = " ".join(query.split())
    bas = q.lower()
    if "from live_now" in bas:
        return _direct_maintenant()
    if "from live_series" in bas:
        return _series_live(re.findall(r"'([^']+)'", q))
    if "from live_qa_daily" in bas:
        return _bilan_collecte()
    if "from live_matches where id_match" in bas:
        return _collecte_de(str((params or {}).get("id")))
    if "from live_matches" in bas:
        return _matchs_collectes()
    if bas.startswith("select minutes, score, surface"):
        d = _match_joue(str((params or {}).get("id")))
        # Comme en vrai : Flashscore ne donne pas les stats de tous les matchs.
        if d is None:
            return pd.DataFrame()
        vide = int(str(params["id"])[2:]) % 11 == 0
        return pd.DataFrame([{k: None if vide and k[:2] in ("w_", "l_") else v for k, v in d.items() if k != "points"}])
    if "from live_points" in bas:
        idents = re.findall(r"'([^']+)'", q)
        gardes, s = _points_gardes(idents), _series_live(idents)
        if len(s):  # comme la vraie table : « 1,0 », le premier sert
            s = s.rename(columns={"ts": "recv_ts"}).assign(indicator=s["server"].map({"0": "1,0", "1": "0,1"}))
            s = s[["event_id", "recv_ts", "score", "points", "indicator"]]
        return pd.concat([gardes, s], ignore_index=True) if len(gardes) else s
    if "select bankroll" in bas:
        return pd.DataFrame({"bankroll": [5480]})
    if bas.startswith("select m.saison"):
        return pd.DataFrame({"saison": sorted(monde()["regles"]["saison"].unique())})
    if "from bet where" in bas:
        marches = {str(v) for k, v in (params or {}).items() if k != "compte"}
        p = monde()["en_cours"]
        return p[p["ID_MARKET"].isin(marches)].reset_index(drop=True)
    if "from bet b" in bas:
        w = monde()
        if "not m.match_settled in" in bas:
            maj = w["maintenant"] - timedelta(minutes=7)
            return w["en_cours"].assign(odds_maj=maj)
        return w["regles"].copy()
    if "from ws_odds ws" in bas:
        return _suivi_ws()
    if "left join betfair_links" in bas and "interval :minutes" in bas:
        proches = _matchs_a_venir().head(2)
        return proches.iloc[1:2]
    if "as total_matches" in bas:
        rng = np.random.default_rng(GRAINE + 5)
        lignes = [{"compet": c, "player": j, "total_matches": (t := int(rng.integers(1, 40))),
                   "found_matches": (f := int(rng.binomial(t, 0.0 if i % 9 == 0 else 0.93))),
                   "missing_matches": t - f}
                  for c, noms in (("atp", HOMMES), ("wta", FEMMES))
                  for i, j in enumerate(noms)]
        return pd.DataFrame(lignes)
    if "sum(hors)" in bas:
        return pd.DataFrame({"hors": [37]})
    if "max(maj)" in bas:
        return pd.DataFrame({"updated_at": [pd.Timestamp(now_paris()) - timedelta(minutes=6)]})
    if "_features where" in bas:
        return _features(params)
    if "from predictions where" in bas or "from odds where" in bas:
        m = _un_match((params or {}).get("id_match"))
        if m is None:
            return pd.DataFrame()
        if "from predictions" in bas:
            return pd.DataFrame([{"ID_MATCH": m["ID_MATCH"],
                                  "pred_w_used": 1 / m["p_modele"],
                                  "pred_l_used": 1 / (1 - m["p_modele"]),
                                  "proba_w": m["p_modele"], "proba_l": 1 - m["p_modele"]}])
        return pd.DataFrame([{"id": m["ID_MATCH"], "AvgW": 0.95 / m["p_marche"],
                              "AvgL": 0.95 / (1 - m["p_marche"]),
                              "MaxW": 0.985 / m["p_marche"], "MaxL": 0.985 / (1 - m["p_marche"]),
                              "maj": pd.Timestamp(now_paris()) - timedelta(minutes=6)}])
    if "from men_matchs m join odds" in bas or "right join odds o" in bas:
        return _matchs_a_venir()
    raise LookupError(f"base fictive : requete non prevue -- {q[:120]}")
