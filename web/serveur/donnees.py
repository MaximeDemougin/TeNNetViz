"""Ce que le navigateur recoit : des nombres, jamais de mise en forme.

Tout vient de `data.py` et des modules de calcul deja en service : ce fichier
ne refait aucune requete et aucun calcul d'argent, il RANGE.

Les paris regles partent en une fois, une saison a la fois. Le navigateur
filtre, regroupe et retrace sans rien redemander : c'est ce qui rend le site
instantane. Un test compare ses totaux a ceux de `calculs.py`.
"""

from __future__ import annotations

import datetime as dt
import logging
import math
import re
import threading
import time
from collections import defaultdict
from urllib.parse import quote

import numpy as np
import pandas as pd

import data
import live_data
import paris_live
from calculs import preparer, ruban_des_surfaces
from carnet import AVANTAGE_MIN as LAY_MIN, NIVEAUX, preparer as preparer_le_carnet
from demo import active as demo_active
from liste_dense import lignes, mouvements_de_prix
from occasions import AVANTAGE_MIN, preparer as preparer_les_matchs
from regles import points, retards
from web.serveur.match import raconter, recit
from utils import now_paris, to_paris

logger = logging.getLogger(__name__)

#: L'ordre des colonnes d'un pari regle. `lib/paris.js` lit le MEME ordre,
#: recu avec les lignes : rien ne se decale si l'un des deux change.
COLONNES = ("id", "tennet", "quand", "match", "joueur", "circuit", "niveau", "tour", "surface",
            "score", "ratio", "tournoi", "mise", "gain", "attendu", "cote", "juste")

#: Les compteurs d'un match en direct (memes cles que `detail_match`).
STATISTIQUES = (("aces", "Aces"), ("doubles_fautes", "Doubles fautes"),
                ("pct_1er_service", "Premières balles, %"),
                ("pct_conversion_bp", "Balles de break converties, %"))


# ── Ranger ────────────────────────────────────────────────────────────


def propre(v):
    """Une valeur que JSON sait ecrire. Un NaN devient `null`, jamais 0."""
    if isinstance(v, dict):
        return {str(k): propre(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [propre(x) for x in v]
    if isinstance(v, (bool, np.bool_)):
        return bool(v)
    if isinstance(v, (int, np.integer)):
        return int(v)
    if isinstance(v, (float, np.floating)):
        return float(v) if math.isfinite(v) else None
    if isinstance(v, (pd.Timestamp, dt.datetime, np.datetime64)):
        return instant(v)
    if v is None or v is pd.NaT or v is pd.NA:
        return None
    return str(v)


def nombre(v, decimales: int = 4):
    v = pd.to_numeric(v, errors="coerce")
    return None if pd.isna(v) else round(float(v), decimales)


def instant(v):
    t = pd.to_datetime(v, errors="coerce")
    return None if pd.isna(t) else t.strftime("%Y-%m-%dT%H:%M")


def texte(v) -> str:
    return "" if v is None or v != v else str(v)


def circuit(v) -> str:
    v = texte(v)
    return v.upper() if v.lower() in ("atp", "wta") else v.title()


def niveau(v) -> str:
    """« Atp - ATP 250/500 » -> « ATP 250/500 » : le circuit ne se dit qu'une fois."""
    v = re.sub(r"^(Atp|Wta)\b", lambda m: m[0].upper(), texte(v))
    return re.sub(r"^(ATP|WTA) - (?=\1 )", "", v).replace(" - ", ", ")


def tour(v) -> str:
    return texte(v).replace("emes de finale", "es de finale")


def camps(match) -> tuple[str, str]:
    a, _, b = texte(match).partition(" - ")
    return a, b


def lien(ident) -> str | None:
    """La page du match. Aucun lien sur la base fictive : il menerait nulle part."""
    ident = texte(ident)
    return None if demo_active() or not ident else f"https://www.flashscore.fr/match/{quote(ident, safe='')}"


def _identifiant(v) -> str:
    """505311.0 -> « 505311 »."""
    if isinstance(v, float) and v == v and v.is_integer():
        v = int(v)
    return texte(v)


# ── Les paris regles ──────────────────────────────────────────────────

_verrous: dict[int, threading.Lock] = defaultdict(threading.Lock)
_vus: dict[int, set[str]] = {}


def _paris_en_cours(compte: int) -> pd.DataFrame:
    """Les paris en cours. Quand l'un d'eux n'y est plus, il vient de se regler :
    les paris regles, gardes dix minutes en memoire, se relisent. Sans cela il
    n'etait NULLE PART pendant ce temps, et son annonce ne venait jamais.

    `paris` passe aussi par ici : le site demande les deux en meme temps, et la
    premiere reponse partie ne doit pas etre l'ancienne."""
    with _verrous[compte]:
        d = data._prepare_bets_data_cached(compte, False, None)
        vus = set() if d is None or d.empty else set(d["ID_MATCH"].astype(str))
        if _vus.get(compte, vus) - vus:
            for f in (data._load_bets_cached, data._prepare_bets_data_cached, data.saisons_disponibles,
                      data._load_bankroll_cached):
                f.clear()
        _vus[compte] = vus
    return d


def saison_par_defaut(compte: int) -> str | None:
    _paris_en_cours(compte)
    return next((str(s) for s in data.saisons_disponibles(compte)), None)


def paris(compte: int, saison: str | None) -> dict:
    _paris_en_cours(compte)
    saisons = [str(s) for s in data.saisons_disponibles(compte)]
    if saison != "Toutes" and saison not in saisons:
        saison = saisons[0] if saisons else None
    d = preparer(data._prepare_bets_data_cached(compte, True, saison))
    return {
        "saison": saison, "colonnes": list(COLONNES),
        "lignes": [[
            texte(r["ID_MATCH"]), _identifiant(r.get("ID_TENNET")), instant(r["quand"]), texte(r["Match"]),
            texte(r["player_bet"]), circuit(r.get("Compétition")), niveau(r.get("Type de tournoi")),
            tour(r.get("Round")), texte(r.get("Surface")), texte(r.get("Score")), texte(r.get("Ratio Odds")),
            texte(r.get("Tournoi")), nombre(r["mise"]), nombre(r["gain"]), nombre(r["attendu"]),
            nombre(r["Cote"]), nombre(r["Prédiction"])] for r in d.to_dict("records")],
        "surfaces": [{"surface": x["surface"], "debut": x["debut"].strftime("%Y-%m-%d"),
                      "fin": x["fin"].strftime("%Y-%m-%d")} for x in ruban_des_surfaces(d)]
        if saison not in (None, "Toutes") else [],
    }


# ── Ce qui se suit : paris en cours, matchs a venir, points a verifier ─


def _en_cours(p: pd.DataFrame, m: pd.Timestamp) -> list[dict]:
    if p is None or p.empty:
        return []
    p = p.assign(Date=pd.to_datetime(p["Date"], errors="coerce")).sort_values(
        "Date", kind="stable", na_position="last")
    out = []
    for r in p.to_dict("records"):
        a, b = camps(r["Match"])
        joueur = texte(r["player_bet"]) or a
        mise, cote, juste = nombre(r["Mise"]) or 0.0, nombre(r["Cote"]), nombre(r["Prédiction"])
        out.append({
            "id": texte(r["ID_MATCH"]), "tennet": _identifiant(r.get("ID_TENNET")), "lien": lien(r["ID_MATCH"]),
            "match": texte(r["Match"]), "joueur": joueur, "adverse": b if joueur == a else a,
            "quand": instant(r["Date"]), "commence": bool(pd.notna(r["Date"]) and r["Date"] <= m),
            "tournoi": texte(r.get("Tournoi")), "circuit": circuit(r.get("Compétition")),
            "niveau": niveau(r.get("Type de tournoi")), "tour": tour(r.get("Round")),
            "surface": texte(r.get("Surface")), "cote": cote, "juste": juste, "mise": mise,
            "possible": round(mise * ((cote or 1.0) - 1), 4),
            "attendu": nombre(r.get("Marge attendue")),
            "marge": round((cote / juste - 1) * 100, 4) if cote and juste else None})
    return out


def _a_venir(futurs: pd.DataFrame, paries: set[str]) -> list[dict]:
    def camp(c):
        return {"nom": texte(c["nom"]), "prix": nombre(c["prix"]), "juste": nombre(c["juste"]),
                "marge": nombre(c["avantage"]), "exchange": bool(c["exchange"]), "ok": bool(c["occasion"])}
    return [] if futurs.empty else [{
        "id": texte(r["ID_MATCH"]), "tennet": _identifiant(r.get("ID_TENNET")), "lien": lien(r["ID_MATCH"]),
        "quand": instant(r["Date"]), "tournoi": texte(r["Tournoi"]), "circuit": circuit(r["Compétition"]),
        "niveau": texte(r["Level"]), "tour": tour(r["Round"]), "surface": texte(r["Surface"]),
        "maj": instant(r["maj"]), "a": camp(r["a"]), "b": camp(r["b"]),
        "parie": texte(r["ID_MATCH"]) in paries}
        for r in futurs.sort_values("Date", kind="stable", na_position="last").to_dict("records")]


def suivi(compte: int) -> dict:
    """Ce qui bouge dans la journee ; le navigateur le redemande chaque minute."""
    m = pd.Timestamp(now_paris())
    en_cours = _paris_en_cours(compte)
    saisons = [str(s) for s in data.saisons_disponibles(compte)]
    try:
        brut = data.load_future_matchs()
        futurs = preparer_les_matchs(brut) if brut is not None and len(brut) else pd.DataFrame()
    except Exception:
        logger.exception("matchs a venir")
        futurs = None
    try:
        sans_marche = len(data.load_future_matchs_missing_betfair(60))
    except Exception:
        logger.exception("matchs sans marche")
        sans_marche = None
    maj = data.load_odds_latest_maj_time()
    bankroll = data._load_bankroll_cached(compte)
    proches = 0 if futurs is None or futurs.empty else int((futurs["Date"] <= m + pd.Timedelta(hours=3)).sum())
    regles = data._prepare_bets_data_cached(compte, True, saisons[0] if saisons else None)
    tous = points(preparer(regles), en_cours, m, bankroll, sans_marche, maj, proches)
    vus = _en_cours(en_cours, m)
    return {
        "maintenant": instant(m), "saisons": saisons, "bankroll": nombre(bankroll),
        "en_cours": vus, "marge_min": AVANTAGE_MIN,
        # `None` = illisible ; une liste vide = aucun match. Les deux se disent.
        "a_venir": None if futurs is None else _a_venir(futurs, {p["id"] for p in vus}),
        "cotes_maj": instant(maj),
        "points": [{"niveau": p.niveau, "titre": p.titre, "detail": p.detail} for p in tous],
    }


# ── La fiche d'un match : l'avis du modele, le marche, les mesures ────


def _face_a_face(df, colonnes) -> list[dict]:
    if df is None or df.empty:
        return []
    r = df.iloc[0]
    return [{"nom": nom, "a": nombre(r.get(a)), "b": nombre(r.get(b))} for nom, a, b in colonnes
            if a in r.index and b in r.index]


def fiche(ident: str, tennet: str, nom_du_circuit: str, match: str = "") -> dict:
    double = nom_du_circuit.lower() == "doubles"
    cle = ident if double else tennet
    f = data.load_match_features(cle, nom_du_circuit) if cle else None
    mesures = []
    if f is not None and not f.empty:
        r = f.iloc[0]
        par_nom = {str(c).lower(): c for c in r.index}
        for bas, col in par_nom.items():
            if bas.startswith("winner_") and f"loser_{bas[7:]}" in par_nom:
                mesures.append({"nom": bas[7:], "a": nombre(r[col]), "b": nombre(r[par_nom[f"loser_{bas[7:]}"]])})
    return {
        "modele": _face_a_face(data.load_match_predictions(ident),
                               [("Retenue", "pred_w_used", "pred_l_used"), ("Brute", "pred_w", "pred_l")]),
        "marche": _face_a_face(data.load_match_odds(ident),
                               [("Moyenne", "AvgW", "AvgL"), ("Meilleure", "MaxW", "MaxL")]),
        "mesures": mesures,
        "match": raconter(ident, nom_du_circuit, camps(match)),
    }


# ── En direct ─────────────────────────────────────────────────────────


def _etat_du_flux(en_cours: pd.DataFrame) -> dict | None:
    """Les quatre pannes que la page d'origine savait nommer, dans le meme
    ordre : dire LAQUELLE evite de redemarrer la mauvaise machine."""
    if live_data.publieur_arrete(en_cours):
        return {"niveau": "agir", "titre": "Le publieur du direct semble arrêté",
                "detail": f"Aucun signe de vie depuis plus de {live_data.SEUIL_BATTEMENT_ARRETE_S:.0f} s."}
    if live_data.publieur_ecritures_refusees(en_cours):
        return {"niveau": "agir", "titre": "Le publieur tourne, mais n'arrive plus à écrire",
                "detail": "Vérifie sa connexion à la base. Le redémarrer ne servirait à rien."}
    if live_data.source_score_figee():
        return {"niveau": "surveiller", "titre": "La source des scores répond mais ne bouge plus",
                "detail": "Les scores affichés sont les derniers reçus."}
    if live_data.capteur_score_mort(en_cours):
        return {"niveau": "agir", "titre": "Le capteur de score semble arrêté",
                "detail": "Le publieur, lui, répond toujours : c'est le capteur qu'il faut relancer."}
    return None


def _joues(matchs: pd.DataFrame) -> pd.DataFrame:
    """Les matchs COMMENCES : un match annonce sans score ni cote n'apprend rien."""
    if not {"score", "points"} <= set(matchs.columns):
        return matchs
    marches = matchs["id_market"] if "id_market" in matchs.columns else [None] * len(matchs)
    return matchs[[live_data.a_joue(sc, pt, cotes_bougent=not pd.isna(mk) and str(mk or "") != "")
                   for sc, pt, mk in zip(matchs["score"], matchs["points"], marches)]]


def _positions(compte: int, matchs: pd.DataFrame) -> dict:
    """Les paris du compte sur les matchs affiches. Un echec n'emporte pas la
    liste : les deux tables ne vivent pas dans la meme base."""
    try:
        marches = [m for m in matchs.get("id_market", pd.Series(dtype=object))
                   if m is not None and str(m) not in ("", "nan")]
        return paris_live.positions(paris_live.charger_paris(compte, marches), matchs.to_dict("records"))
    except Exception:
        logger.exception("positions du direct")
        return {}


def _heure(ts):
    if ts is None or pd.isna(ts):
        return None
    return to_paris(pd.to_datetime(float(ts), unit="s")).strftime("%Y-%m-%dT%H:%M:%S")


def direct(compte: int) -> dict:
    maintenant = time.time()
    matchs = live_data.charger_matchs()
    en_cours = matchs[matchs["en_cours"]] if "en_cours" in matchs.columns else matchs
    finis = matchs[~matchs["en_cours"]] if "en_cours" in matchs.columns else matchs.iloc[0:0]
    en_cours = live_data.ordonner_par_tournoi(_joues(en_cours))
    pos = _positions(compte, matchs)
    try:
        bouge = mouvements_de_prix(live_data.charger_mouvements(
            ",".join(en_cours["event_ids"].astype(str))), maintenant) if len(en_cours) else {}
    except Exception:
        logger.exception("mouvements de prix")  # un confort : la liste vit sans lui
        bouge = {}

    def ranger(df, mvt):
        return [{**x, "debut": _heure(x["debut"])} for x in lignes(df, maintenant, mvt, positions=pos)]

    return propre({
        "a": _heure(maintenant), "etat": _etat_du_flux(en_cours), "vide": bool(matchs.empty),
        "en_cours": ranger(en_cours, bouge), "finis": ranger(finis, None)})


def direct_match(compte: int, idents: str) -> dict | None:
    matchs = live_data.charger_matchs()
    demandes = {i.strip() for i in idents.split(",") if i.strip()}
    colonne = "event_ids" if "event_ids" in matchs.columns else "event_id"
    choisi = matchs[matchs[colonne].map(
        lambda ids: bool(demandes & {i.strip() for i in str(ids).split(",")}))] if len(matchs) else matchs
    if choisi.empty:
        return None
    m = choisi.iloc[0]
    serie = live_data.charger_serie(m.get("event_ids") or m.get("event_id"))
    colonnes = [c for c in ("score", "points", "evenement", "back_odds_a", "lay_odds_a",
                            "back_odds_b", "lay_odds_b") if serie is not None and c in serie.columns]
    p = (_positions(compte, choisi).get(str(m.get("event_id") or "")) or {})
    garde = ("n", "mise", "gain", "cash_out", "cote_equivalente", "cote_modele", "valeur",
             "avant_match_min", "cote_courante")
    sens = {c: texte((p[c]["paris"][0] or {}).get("side_back_lay")).lower() for c in ("a", "b") if p.get(c)}
    return propre({
        "chance_a": live_data.probabilite_implicite(m.get("back_odds_a"), m.get("lay_odds_a"),
                                                    m.get("back_odds_b"), m.get("lay_odds_b")),
        "statistiques": [{"nom": nom, "a": m.get(f"{c}_a"), "b": m.get(f"{c}_b")} for c, nom in STATISTIQUES
                         if not (pd.isna(m.get(f"{c}_a")) and pd.isna(m.get(f"{c}_b")))],
        "jeux": live_data.chronologie(m.get("chronologie")),
        "recit": recit(serie),
        "serie": [] if serie is None or serie.empty else [
            {"t": _heure(r["ts"]), **{c: r[c] for c in colonnes}} for r in serie.to_dict("records")],
        "positions": {c: {**{k: p[c].get(k) for k in garde}, "sens": sens[c]} for c in sens},
        "non_rattaches": len(p.get("non_rattaches") or []),
    })


# ── La sante des machines ─────────────────────────────────────────────


def sante(compte: int) -> dict:
    m = pd.Timestamp(now_paris())
    r = retards(data._prepare_bets_data_cached(compte, False, None), m)
    try:
        o = data.load_future_matchs_missing_betfair(60).copy()
        o["Date"] = pd.to_datetime(o["tourney_date"], errors="coerce")
        orphelins = [{"id": texte(x["ID_MATCH"]), "quand": instant(x["Date"]), "circuit": circuit(x["compet"]),
                      "match": f"{x['winner_name']} - {x['loser_name']}", "tournoi": texte(x["tourney_name"])}
                     for x in o.sort_values("Date", kind="stable", na_position="last").to_dict("records")]
    except Exception:
        logger.exception("matchs sans marche")
        orphelins = None
    return {
        "retards": [{"id": texte(x["ID_MATCH"]), "match": texte(x["Match"]), "circuit": circuit(x["Compétition"]),
                     "quand": instant(x["Date"]), "heures": nombre(x["heures"], 1)} for x in r.to_dict("records")],
        "orphelins": orphelins}


def couverture(debut: dt.date) -> dict:
    """Les joueurs que la recherche OrbitX trouve mal, dans SON perimetre."""
    df = data.load_players_betfair_coverage(debut)
    return {
        "hors_perimetre": int(data.load_orbit_search_out_of_scope_count(debut)),
        "joueurs": [] if df is None or df.empty else [
            {"joueur": texte(r["player"]), "circuit": circuit(r["compet"]), "matchs": int(r["total_matches"]),
             "trouves": int(r["found_matches"])} for r in df.to_dict("records")]}


# ── Le carnet OrbitX ──────────────────────────────────────────────────

ORBITX = "https://www.orbitxch.com/customer/sport/2/market/{}"


def cotes() -> dict:
    """Les trois meilleurs prix de chaque cote, et ce que vaut un lay."""
    m = pd.Timestamp(now_paris())
    brut = data.load_ws_odds_monitor()
    t = pd.DataFrame() if brut is None or brut.empty else preparer_le_carnet(brut, m).sort_values(
        "tourney_date", kind="stable", na_position="last")

    def camp(r, c, nom, juste):
        def prix(sens):
            return [[nombre(r.get(f"{c}_{sens}{n}")), nombre(r.get(f"{c}_{sens}{n}_size"), 0)] for n in NIVEAUX]
        return {"nom": texte(r[nom]), "juste": nombre(r[juste]), "back": prix("back"), "lay": prix("lay"),
                "avantage": nombre(r[f"{c}_av"]), "ok": bool(r[f"{c}_occasion"])}

    return {"minimum": LAY_MIN, "maintenant": m.strftime("%Y-%m-%dT%H:%M:%S"), "marches": [{
        "id": texte(r["ID_MATCH"]), "marche": texte(r.get("ID_MARKET")),
        "lien": None if demo_active() or not texte(r.get("ID_MARKET")) else ORBITX.format(
            quote(texte(r["ID_MARKET"]), safe="")),
        "quand": instant(r["tourney_date"]), "commence": bool(r["commence"]), "circuit": circuit(r["compet"]),
        "tournoi": texte(r["tourney_name"]), "maj": None if pd.isna(r["updated_at"]) else
        r["updated_at"].strftime("%Y-%m-%dT%H:%M:%S"), "releves": int(nombre(r.get("n_updates"), 0) or 0),
        "a": camp(r, "home", "winner_name", "pred_w_used"),
        "b": camp(r, "away", "loser_name", "pred_l_used")} for r in t.to_dict("records")]}


# ── La collecte du direct ─────────────────────────────────────────────


def collecte() -> dict:
    """Le bilan de chaque nuit, juge par SES seuils, et les matchs collectes.

    Aucun indicateur n'est recalcule ici : deux calculs finiraient par differer.
    Une journee sans mesure reste « sans mesure », jamais 0 %."""
    bilan = live_data.charger_bilan_qa()
    juge = pd.DataFrame() if bilan is None or bilan.empty else live_data.bilan_juge(bilan)
    if len(juge):
        juge = juge.sort_values("day", ascending=False, kind="stable", na_position="last")
    passes = live_data.charger_matchs_passes()
    par_match: dict[str, dict] = {}
    for r in ([] if passes is None or passes.empty else passes.sort_values(
            ["day", "start_ts"], ascending=False, kind="stable", na_position="last").to_dict("records")):
        # Une rencontre a une ligne par journee, et parfois deux identifiants.
        cle = texte(r.get("match_id")) or texte(r["event_id"])
        m = par_match.setdefault(cle, {
            "ids": [], "jour": texte(r.get("day"))[:10], "quand": _heure(r.get("start_ts")),
            "a": texte(r.get("participant1")), "b": texte(r.get("participant2")),
            "circuit": circuit(r.get("tour_type")), "tournoi": texte(r.get("league")), "apparie": False})
        if texte(r["event_id"]) not in m["ids"]:
            m["ids"].append(texte(r["event_id"]))
        m["apparie"] |= bool((nombre(r.get("matched")) or 0) == 1)
    return propre({
        "indicateurs": [{"cle": k, "nom": i.libelle, "sur": i.denominateur, "seuil": i.seuil, "sens": i.sens}
                        for k, i in live_data.INDICATEURS_QA.items()],
        "jours": [{"jour": texte(r.get("day"))[:10], "marches": r.get("n_markets"), "appels": r.get("api_calls"),
                   "inversions": r.get("n_inversions"),
                   **{k: {"valeur": r.get(k), "verdict": r[f"verdict_{k}"]} for k in live_data.INDICATEURS_QA}}
                  for r in juge.to_dict("records")],
        "matchs": [{**m, "ids": ",".join(m["ids"])} for m in par_match.values()]})


def match_collecte(idents: str) -> dict:
    """Un match passe : son dernier score, et ses cotes si la base les a gardees."""
    points_, serie = live_data.charger_points(idents), live_data.charger_serie(idents)
    n = 0 if points_ is None else len(points_)
    dernier = points_.iloc[-1] if n else None
    vues = [] if serie is None or serie.empty else serie.to_dict("records")
    garde = ("score", "points", "back_odds_a", "lay_odds_a", "back_odds_b", "lay_odds_b")
    return propre({"releves": n, "score": None if dernier is None else dernier.get("score"),
                   "serie": [{"t": _heure(r["ts"]), **{c: r.get(c) for c in garde}} for r in vues]})
