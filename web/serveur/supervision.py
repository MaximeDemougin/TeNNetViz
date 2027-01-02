"""La vie des machines et des comptes, pour qui les tient (`TENNETVIZ_SUPERVISEUR`).

Rien n'est invente ici. Les trois serveurs ecrivent deja leurs signes de vie, leurs
echecs et leurs alertes en base, et `Prod/Utils/heartbeat.py` dit ce qui est en
retard, en echec ou muet. On charge CE fichier : la page et les emails d'alerte ne
peuvent pas se contredire.

Les journaux se lisent sur place, ou par ssh pour les autres serveurs. Le navigateur
ne choisit que dans une liste : ni chemin ni commande ne vient de lui. Et rien ne
sort sans passer par `masquer`.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import importlib.util
import json
import logging
import os
import re
import shlex
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import memoire
from config import BDD_TENNIS
from demo import active as demo_active
from utils import PARIS_TZ, now_paris
from web.serveur import caisse, donnees
from web.serveur import ordres as carnet

logger = logging.getLogger(__name__)

#: Ce que fait chaque tache, en francais, et ou la ranger.
TACHES = {
    "bet_auto": ("Paris", "Robot de paris"), "orbit_search": ("Paris", "Liens vers OrbitX"), "orbit_results": ("Paris", "Résultats OrbitX"),
    "get_odds": ("Cotes", "Relevé des cotes"), "opening_odds": ("Cotes", "Cotes d'ouverture"), "backfill_odds_all": ("Cotes", "Cotes manquantes"),
    "carnet_precoce": ("Cotes", "Carnets OrbitX"), "compact_carnet_precoce": ("Cotes", "Rangement des carnets"),
    "compact_market_tape": ("Cotes", "Rangement des prix"),
    "features_moteur_atp": ("Prédictions", "Mesures hommes"), "gp_atp_etat": ("Prédictions", "Niveau des hommes"),
    "features_doubles_a": ("Prédictions", "Mesures doubles A"), "features_doubles_b": ("Prédictions", "Mesures doubles B"),
    "corrections_hommes": ("Prédictions", "Corrections hommes"), "corrections_femmes": ("Prédictions", "Corrections femmes"),
    "conditions_hommes": ("Prédictions", "Conditions hommes"), "conditions_femmes": ("Prédictions", "Conditions femmes"),
    "get_next_matchs": ("Données", "Nouveaux matchs"), "get_new_ranks": ("Données", "Classements"), "update_stats": ("Données", "Statistiques"),
    "reprise_stats": ("Données", "Statistiques manquantes"), "collecte_itf_simples": ("Données", "ITF simples"),
    "collecte_itf_doubles": ("Données", "ITF doubles"), "contrat_donnees": ("Données", "Contrôle des données"),
    "watchdog": ("Suivi", "Surveillance"), "digest": ("Suivi", "Email de 8 h"), "email_hebdo": ("Suivi", "Email de la semaine"),
    "etat_widget": ("Suivi", "Widget du téléphone"), "sauvegarde_tennetviz": ("Suivi", "Copie du site"),
}
FAMILLES = ("Paris", "Cotes", "Prédictions", "Données", "Suivi", "Autres")
#: Ni des taches, ni encore en service : montrees seulement si elles echouent.
DISCRETES = re.compile(r"^(integrite_|disque$|ao_flux$|execution_dashboard$)")
#: Les journaux qu'on peut lire, du plus utile au moins utile.
JOURNAUX = {
    "server1": ("bet_auto", "get_odds", "watchdog", "get_next_matchs", "opening_odds", "orbit_results", "carnet_precoce", "features_moteur_atp",
                "features_doubles_b", "corrections_hommes", "corrections_femmes", "conditions_hommes", "conditions_femmes", "get_new_ranks",
                "reprise_stats", "collecte_itf_simples", "collecte_itf_doubles", "contrat_donnees", "digest"),
    "server2": ("bet_auto", "orbit_search", "update_stats", "backfill_odds_all", "orbit_results", "watchdog", "digest"),
    "server3": ("bet_auto", "orbit_results", "watchdog"),
}
NIVEAUX = {"🚨": "agir", "⚠️": "surveiller", "ℹ️": "info"}
RANG = {"agir": 0, "surveiller": 1, "info": 2, "ok": 3}
#: Deja dit, et plus fraichement, par l'etat des taches.
DEJA_DIT = re.compile(r"^(echec|cron|boucle|noeud|login_orbitx)_")
#: Une alerte sans suite depuis ce temps n'en est plus une : elle se repete chaque jour tant qu'elle dure.
OUBLI_S, FRAIS_S = 3 * 86400, 15 * 60
HISTOIRE_J = 8


# ── Qui, et ou ────────────────────────────────────────────────────────


def superviseurs() -> set[int]:
    """Vide : personne. C'est une page a ouvrir, pas a fermer."""
    return {1} if demo_active() else {int(x) for x in os.getenv("TENNETVIZ_SUPERVISEUR", "").split(",") if x.strip().isdigit()}


def machines() -> dict[str, dict]:
    """`1=server1,8=server2:ubuntu@adresse` : le compte, son serveur, et comment y aller."""
    if demo_active():
        return {f"server{i}": {"compte": i, "adresse": None} for i in (1, 2, 3)}
    out = {}
    for x in os.getenv("TENNETVIZ_MACHINES", "1=server1").split(","):
        compte, _, reste = x.strip().partition("=")
        nom, _, adresse = reste.partition(":")
        if compte.isdigit() and nom:
            out[nom] = {"compte": int(compte), "adresse": adresse or None}
    return out


def _serveur(noeud) -> str:
    return re.sub(r"^server(\d+)$", r"Serveur \1", str(noeud or ""))


def _tennetpy() -> Path:
    return Path(os.getenv("TENNETPY") or Path.home() / "Documents" / "TeNNetPy")


_charge: tuple[float, object] | None = None


def _regles():
    """Les regles des emails d'alerte, relues quand leur fichier change."""
    global _charge
    if demo_active():
        rien = lambda *a, **k: []  # noqa: E731
        return SimpleNamespace(JOBS_ATTENDUS={}, NOEUDS=list(machines()), retards=rien, echecs=rien, boucles_muettes=rien,
                               boucles_attendues=lambda l: {}, noeuds_sourds=rien)
    f = _tennetpy() / "Prod" / "Utils" / "heartbeat.py"
    t = f.stat().st_mtime
    if _charge is None or _charge[0] != t:
        spec = importlib.util.spec_from_file_location("tennet_heartbeat", f)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        _charge = (t, m)
    return _charge[1]


# ── Ne rien laisser passer ────────────────────────────────────────────

_MASQUES = (
    (re.compile(r"(?i)((?:set-)?cookies?|authorization)(['\"]?\s*[:=]).*"), r"\1\2 ***"),
    (re.compile(r"(?i)\b([\w-]*(?:passw(?:or)?d|passwd|pwd|mot_de_passe|secret|token|api[_-]?key|csrf|session_?id|BIAB)[\w-]*['\"]?\s*[:=]\s*)(?:'[^']*'|\"[^\"]*\"|[^\s,;&})]+)"), r"\1***"),
    (re.compile(r"://[^/\s:@]+:[^/\s@]+@"), "://***@"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "***@***"),
    (re.compile(r"(?<![\w/.-])[A-Za-z0-9_+=-]{32,}(?![\w/.-])"), lambda m: "***" if re.search(r"\d", m[0]) and re.search(r"[A-Za-z]", m[0]) else m[0]),
    (re.compile(r"\x1b\[[0-9;]*[A-Za-z]"), ""),
)


def masquer(texte) -> str:
    t = str(texte or "")
    for motif, par in _MASQUES:
        t = motif.sub(par, t)
    return t


def _court(texte, n: int = 240) -> str:
    t = re.sub(r"\s+", " ", masquer(texte)).strip()
    return t if len(t) <= n else t[:n - 1].rstrip() + "…"


def _raison(erreur) -> str:
    """La derniere ligne d'une erreur : c'est elle qui dit pourquoi."""
    l = [x.strip() for x in str(erreur or "").splitlines() if x.strip()]
    return _court(l[-1]) if l else ""


def duree(s: float) -> str:
    m = max(0, int(s // 60))
    return f"{m} min" if m < 120 else f"{m // 60} h" if m < 2880 else f"{m // 1440} jours"


# ── L'etat des taches ─────────────────────────────────────────────────

_SIGNES = """SELECT job, noeud, UNIX_TIMESTAMP(debut) AS debut, UNIX_TIMESTAMP(fin) AS fin, code, lignes, erreur, echecs_consecutifs,
 UNIX_TIMESTAMP(maj) AS maj, n_tracked, login_ok, ao_state, bankroll, mail_failed, internet_ko FROM job_heartbeat"""
_ALERTES = f"""SELECT UNIX_TIMESTAMP(ts) AS t, noeud, signal_, gravite, sujet, type_, entree FROM alert_decisions
 WHERE decision = 'file' AND ts > NOW() - INTERVAL {HISTOIRE_J} DAY ORDER BY id"""
_ECHECS = f"""SELECT job, noeud, UNIX_TIMESTAMP(fin) AS t, code, erreur FROM job_run
 WHERE code <> 0 AND fin > NOW() - INTERVAL {HISTOIRE_J} DAY ORDER BY id DESC LIMIT 200"""


def _sql(requete: str) -> list[dict]:
    from db_utils.db_utils import read_sql_query

    d = read_sql_query(BDD_TENNIS, requete)
    l = d.astype(object).where(d.notna(), None).to_dict("records")
    # pandas met des virgules aux entiers d'une colonne a trous, et MySQL rend des Decimal.
    return [{k: float(v) if k in ("t", "debut", "fin", "maj") and v is not None else int(v) if isinstance(v, float) and v.is_integer() else v
             for k, v in x.items()} for x in l]


def nom(job: str) -> str:
    return TACHES.get(job, ("", job))[1]


def _parler(titre: str) -> str:
    """« orbit_results échoue » -> « Résultats OrbitX échoue »."""
    return re.sub(r"\b[a-z]+(?:_[a-z]+)+\b", lambda m: nom(m[0]), _court(titre, 120))


def taches(lignes: list[dict], r, t: float) -> list[dict]:
    """Chaque tache de chaque serveur, et ce qui lui arrive."""
    dits: dict[tuple, tuple[str, str]] = {}

    def dire(job, noeud, niveau, texte):
        vu = dits.get((job, noeud))
        if vu is None or RANG[niveau] < RANG[vu[0]]:
            dits[job, noeud] = (niveau, texte)

    for x in r.echecs(lignes):
        fois = f"{x['echecs']} fois de suite" if x["echecs"] > 1 else "au dernier passage"
        dire(x["job"], x["noeud"], NIVEAUX[x["gravite"]], x.get("contenu") or f"A échoué {fois}")
    for x in r.retards(r.JOBS_ATTENDUS, lignes, t):
        if x["retard_s"] is not None:  # jamais vu : pas encore installe, les emails n'en disent rien non plus
            dire(x["job"], x["noeud"], NIVEAUX[x["gravite"]], f"Pas passé depuis {duree(x['retard_s'])}")
    for x in r.boucles_muettes(r.boucles_attendues(lignes), lignes, t):
        if x["age_s"] is not None:
            dire(x["job"], x["noeud"], "agir", f"Arrêté depuis {duree(x['age_s'])}")
    for x in r.noeuds_sourds(list(machines()), lignes, t):
        dire("watchdog", x["noeud"], "agir", "Serveur muet" + (f" depuis {duree(x['age_s'])}" if x["age_s"] else ""))
    out = []
    for l in lignes:
        job, noeud = l["job"], l["noeud"]
        if job == "bet_auto" and l["maj"] and t - l["maj"] < FRAIS_S and l["login_ok"] is not None and not l["login_ok"] and l["n_tracked"] != 0:
            dire(job, noeud, "agir", "N'arrive plus à se connecter à OrbitX")
        niveau, texte = dits.get((job, noeud), ("ok", ""))
        if noeud not in machines() or (niveau == "ok" and DISCRETES.match(job)):
            continue
        out.append({"job": job, "nom": nom(job), "famille": TACHES.get(job, ("Autres",))[0], "noeud": noeud, "serveur": _serveur(noeud),
                    "niveau": niveau, "dit": texte, "raison": _raison(l["erreur"]) if l["code"] else "",
                    "age": max(0, round(t - l["maj"])) if l["maj"] else None,
                    "duree": round(l["fin"] - l["debut"]) if l["fin"] and l["debut"] and l["fin"] >= l["debut"] else None})
    rang = {j: i for i, j in enumerate(TACHES)}
    return sorted(out, key=lambda x: (FAMILLES.index(x["famille"]), rang.get(x["job"], 99), x["job"], x["noeud"]))


# ── Ce qui s'est passe ────────────────────────────────────────────────


def _quand(t: float) -> str:
    return dt.datetime.fromtimestamp(t, PARIS_TZ).strftime("%Y-%m-%dT%H:%M")


def histoire(alertes: list[dict], echecs: list[dict], t: float) -> tuple[list[dict], list[dict]]:
    """(les alertes encore ouvertes, tout ce qui s'est passe), le plus recent d'abord."""
    ouvertes, tout = {}, []
    for a in alertes:
        try:
            e = json.loads(a["entree"] or "{}")
        except ValueError:
            e = {}
        if a["signal_"].startswith("echec_") and a["gravite"] == "ℹ️":
            continue  # le passage rate est deja la, avec sa raison
        cle = (a["signal_"], a["noeud"])
        if a["type_"] == "retabli":
            x = ouvertes.pop(cle, None)
            if x is None and a["signal_"].startswith("echec_"):
                continue
            if x is None:  # commencee avant la fenetre
                x = {"t": e.get("depuis") or a["t"], "signal": a["signal_"], "niveau": NIVEAUX.get(a["gravite"], "info"),
                     "titre": _parler(a["sujet"]), "detail": "", "action": "", "serveur": _serveur(a["noeud"])}
                tout.append(x)
            x["dure"] = duree(a["t"] - x["t"])
            continue
        vue = ouvertes.get(cle)
        x = {"t": a["t"], "signal": a["signal_"], "niveau": NIVEAUX.get(a["gravite"], "info"), "titre": _parler(a["sujet"]),
             "detail": _court(e.get("corps")), "action": _court(e.get("action"), 160), "serveur": _serveur(a["noeud"]), "vu": a["t"]}
        if a["type_"] == "alerte" and vue:
            vue.update(x, t=vue["t"])  # la meme, redite
        else:
            tout.append(x)
            if a["type_"] == "alerte":
                ouvertes[cle] = x
    for a in echecs:
        arret = a["code"] in (129, 130, 143)
        tout.append({"t": a["t"], "signal": "", "niveau": "info", "titre": f"{nom(a['job'])} : {'arrêté à la main' if arret else 'un passage raté'}",
                     "detail": _raison(a["erreur"]), "action": "", "serveur": _serveur(a["noeud"])})
    reste = [x for x in ouvertes.values() if t - x["vu"] < OUBLI_S]
    for x in tout:
        x["ouverte"] = any(x is y for y in reste)
        x["quand"] = _quand(x["t"])
    l = [{k: x.get(k) for k in ("quand", "signal", "niveau", "titre", "detail", "action", "serveur", "dure", "ouverte")}
         for x in sorted(tout, key=lambda x: -x["t"])]
    return [x for x in l if x["ouverte"]], l


# ── Les comptes ───────────────────────────────────────────────────────


def _courbe(compte: int) -> list[list]:
    """Le dernier solde de chaque jour, trente jours au plus."""
    s = caisse._soldes(compte)
    if s.empty:
        return []
    j = s.groupby(s.index.normalize()).last().iloc[-30:]
    return [[i.strftime("%Y-%m-%d"), round(float(v), 2)] for i, v in j.items()]


def _compte(compte: int, qui: str, serveur: str, signe: dict | None, dernier, t: float) -> dict:
    out = {"compte": compte, "nom": qui, "serveur": _serveur(serveur), "noeud": serveur, "lu": True,
           "age": max(0, round(t - signe["maj"])) if signe and signe["maj"] else None,
           "suivis": signe["n_tracked"] if signe else None, "dernier": _quand(dernier) if dernier else None}
    try:
        jour = now_paris().strftime("%Y-%m-%d")
        p = donnees.paris(compte, None)
        l = [dict(zip(p["colonnes"], x)) for x in p["lignes"]]
        auj, cours = [x for x in l if (x["quand"] or "")[:10] == jour], donnees._en_cours(donnees._paris_en_cours(compte), now_paris())
        out |= {"bankroll": donnees.nombre(donnees.data._load_bankroll_cached(compte)), "courbe": _courbe(compte), "saison": p["saison"],
                "gain_jour": round(sum(x["gain"] or 0 for x in auj), 2), "regles_jour": len(auj),
                "gain_saison": round(sum(x["gain"] or 0 for x in l), 2), "paris_saison": len(l),
                "en_cours": len(cours), "engage": round(sum(x["mise"] or 0 for x in cours), 2)}
    except Exception:
        logger.exception("le compte %s est illisible", compte)
        out["lu"] = False
    return out


# ── Le tout ───────────────────────────────────────────────────────────


@memoire.cache_data(ttl=10)
def etat() -> dict:
    t, r = time.time(), _regles()
    lignes, alertes, echecs, derniers = _demonstration(t) if demo_active() else (
        _sql(_SIGNES), _sql(_ALERTES), _sql(_ECHECS),
        {x["compte"]: x["t"] for x in _sql("SELECT ID_USER AS compte, UNIX_TIMESTAMP(MAX(created_at)) AS t FROM Bet GROUP BY ID_USER")})
    T = taches(lignes, r, t)
    ouvertes, tout = histoire(alertes, echecs, t)
    signes, noms = {(l["job"], l["noeud"]): l for l in lignes}, {1: "Max", 2: "Camille", 3: "Lou"} if demo_active() else caisse._comptes()
    robots = {x["noeud"]: x for x in T if x["job"] == "bet_auto"}
    comptes, serveurs = [], []
    for noeud, m in machines().items():
        if m["compte"] in noms:
            c = _compte(1 if demo_active() else m["compte"], noms[m["compte"]], noeud, signes.get(("bet_auto", noeud)), derniers.get(m["compte"]), t)
            robot = robots.get(noeud) or {"niveau": "agir", "dit": "Aucun signe du robot"}
            comptes.append({**c, "compte": m["compte"], "niveau": robot["niveau"], "dit": robot["dit"]})
        w, d = signes.get(("watchdog", noeud)), signes.get(("disque", noeud))
        serveurs.append({"noeud": noeud, "nom": _serveur(noeud), "age": max(0, round(t - w["maj"])) if w and w["maj"] else None,
                         "libre": d["lignes"] if d else None, "journaux": [{"cle": j, "nom": nom(j)} for j in JOURNAUX.get(noeud, ("bet_auto",))]})
    points = [{"niveau": x["niveau"], "titre": x["nom"], "detail": x["dit"], "raison": x["raison"], "serveur": x["serveur"]} for x in T if x["niveau"] != "ok"]
    points += [{"niveau": x["niveau"], "titre": x["titre"], "detail": x["detail"], "raison": x["action"], "serveur": x["serveur"]}
               for x in ouvertes if not DEJA_DIT.match(x["signal"])]
    points.sort(key=lambda x: RANG[x["niveau"]])
    return {"maintenant": now_paris().strftime("%Y-%m-%dT%H:%M"), "niveau": points[0]["niveau"] if points else "ok", "points": points,
            "comptes": comptes, "serveurs": serveurs, "taches": T, "histoire": tout[:150]}


# ── Les journaux ──────────────────────────────────────────────────────

MAX_OCTETS, LIGNES, LARGEUR = 90_000, 250, 600
ERREUR = re.compile(r"\b(ERROR|CRITICAL|FATAL)\b|Traceback|^[\w.]*(?:Error|Exception|Timeout)\b|❌|🚨")
AVIS = re.compile(r"\bWARN(ING)?\b|⚠")
_GREP = r"ERROR|CRITICAL|FATAL|WARN|Traceback|^[A-Za-z_.]*(Error|Exception|Timeout)|❌|🚨|⚠"
#: Une ligne qui se dit « INFO », ou qui dit qu'une alerte va bien, n'est pas un probleme, quel que soit son emoji.
INFO = re.compile(r"\bINFO\b|→ ok\b")
#: Le train-train, mesure sur des semaines de journaux : des centaines par jour, sans effet.
HABITUEL = re.compile(r"kelly_decale|Connection to remote host was lost|Handshake status|WS reconnecting|Read timed out")
DATE = re.compile(r"^\[?(\d{2}/\d{2}/\d{4}|\d{4}-\d{2}-\d{2})[ T]+(\d{2}:\d{2})")
_verrous = {n: threading.Lock() for n in JOURNAUX}
_lus: dict[tuple, tuple[float, str]] = {}


class Injoignable(Exception):
    pass


def _commande(chemin: str, problemes: bool) -> str:
    f = shlex.quote(chemin)
    return (f"grep -aE {shlex.quote(_GREP)} {f} | tail -n 3000 | tail -c 400000; true" if problemes else f"tail -c {MAX_OCTETS} {f}")


def _lancer(noeud: str, commande: str) -> str:
    adresse = machines()[noeud]["adresse"]
    if adresse is None:
        args = ["sh", "-c", commande]
    else:
        # Une seule connexion, gardee deux minutes : pas un nouveau ssh toutes les quatre secondes.
        args = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=6", "-o", "StrictHostKeyChecking=yes", "-o", "ControlMaster=auto",
                "-o", "ControlPersist=120", "-o", f"ControlPath={os.getenv('XDG_RUNTIME_DIR') or '/tmp'}/tennetviz-%C"]
        cle = os.getenv("TENNETVIZ_CLE_SSH")
        args += (["-i", cle] if cle else []) + ["--", adresse, commande]
    try:
        # stderr ferme : la connexion gardee le tiendrait ouvert, et on attendrait sa fin.
        p = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=15)
    except subprocess.TimeoutExpired:
        raise Injoignable(f"{_serveur(noeud)} ne répond pas. Nouvel essai dans un instant.") from None
    if p.returncode == 255 and adresse:
        raise Injoignable(f"{_serveur(noeud)} ne répond pas. Nouvel essai dans un instant.")
    if p.returncode:
        raise Injoignable("Ce journal n'existe pas encore sur ce serveur.")
    return p.stdout.decode("utf-8", "replace")


def _brut(noeud: str, quoi: str, problemes: bool) -> str:
    if demo_active():
        return _journal_invente(quoi)
    cle = (noeud, quoi, problemes)
    with _verrous.setdefault(noeud, threading.Lock()):
        vu = _lus.get(cle)
        if vu and time.monotonic() - vu[0] < (20 if problemes else 2.5):
            return vu[1]
        texte = _lancer(noeud, _commande(str(_tennetpy() / "logs" / f"{quoi}.log"), problemes))
        _lus.clear() if len(_lus) > 12 else None
        _lus[cle] = (time.monotonic(), texte)
        return texte


def lire_lignes(texte: str) -> list[dict]:
    """Chaque ligne, et si c'est une erreur. Ce qui suit un « Traceback » en fait partie."""
    out, dedans = [], False
    for x in texte.splitlines():
        if not x.strip():
            continue
        date = DATE.match(x)
        dedans = "Traceback" in x or (dedans and not date)
        out.append({"n": "erreur" if dedans or ERREUR.search(x) else "avis" if AVIS.search(x) else "", "t": masquer(x)[:LARGEUR]})
        if not dedans and (INFO.search(x) or HABITUEL.search(x)):
            out[-1]["n"] = ""
    return out


def grouper(texte: str) -> list[dict]:
    """Les memes problemes ensemble : combien de fois, et quand pour la derniere."""
    g: dict[str, dict] = {}
    heure = None
    for x in texte.splitlines():
        d = DATE.match(x)
        heure = d[2] if d else heure
        if not x.strip() or x.startswith("Traceback") or INFO.search(x):
            continue
        propre = re.sub(r"^\W*\d[\d/.: ,T-]*", "", masquer(x)).strip()
        cle = re.sub(r"\d+", "#", propre)[:90]
        e = g.pop(cle, None) or {"fois": 0, "niveau": "erreur" if ERREUR.search(x) else "avis", "habituel": bool(HABITUEL.search(x))}
        g[cle] = {**e, "fois": e["fois"] + 1, "heure": heure, "texte": _court(propre, 300)}  # remis a la fin : le plus recent
    return sorted(reversed(g.values()), key=lambda e: e["habituel"])[:60]


def journal(noeud: str, quoi: str, problemes: bool, vu: str) -> dict:
    """`vu` : l'empreinte de ce que le navigateur a deja. Pareil, on ne renvoie rien."""
    if noeud not in machines() or quoi not in JOURNAUX.get(noeud, ("bet_auto",)):
        raise KeyError(quoi)
    texte = _brut(noeud, quoi, problemes)
    marque = hashlib.blake2b(texte.encode(), digest_size=8).hexdigest()
    if marque == vu:
        return {"marque": marque, "pareil": True}
    if problemes:
        return {"marque": marque, "groupes": grouper(texte)}
    if len(texte.encode()) >= MAX_OCTETS:
        texte = texte.partition("\n")[2]  # la premiere ligne est coupee
    return {"marque": marque, "lignes": lire_lignes(texte)[-LIGNES:]}


# ── Les ordres de vente qui attendent ─────────────────────────────────


def _lignes_d_ordres(noeud: str) -> list[str]:
    if demo_active():
        return _ordres_inventes(noeud)
    cle = (noeud, "", False)
    with _verrous.setdefault(noeud, threading.Lock()):
        vu = _lus.get(cle)
        if vu and time.monotonic() - vu[0] < 5:
            return vu[1].splitlines()
        f = str(_tennetpy() / "logs" / "bet_auto.log")
        # Le journal change de fichier a minuit : juste apres, les ordres du soir sont dans l'ancien.
        fichiers = [f"{f}.1", f] if now_paris().hour < 6 else [f]
        texte = _lancer(noeud, f"cat {' '.join(map(shlex.quote, fichiers))} 2>/dev/null | grep -aE {shlex.quote(carnet.MOTIF)} | tail -n 2000; true")
        _lus[cle] = (time.monotonic(), texte)
        return texte.splitlines()


def _prises(compte: int, refs: list[str]) -> dict[str, float]:
    """La mise deja prise de chaque ordre : la base la tient a jour, pas toujours le journal."""
    from db_utils.db_utils import read_sql_query

    refs = [r for r in refs if r.isdigit()]
    if not refs or demo_active():
        return {}
    d = read_sql_query(BDD_TENNIS, f"SELECT ID_REF, odds, stake FROM Bet WHERE ID_USER = :compte AND ID_REF IN ({', '.join(repr(r) for r in refs)})",
                       params={"compte": compte})
    return {str(x["ID_REF"]): float(x["stake"]) / max(float(x["odds"]) - 1, 0.01) for x in d.to_dict("records")}


def _ordres(compte: int, noeud: str) -> dict:
    try:
        ouverts, dernier = carnet.rejouer(_lignes_d_ordres(noeud))
        prises = _prises(compte, [o["ref"] for o in ouverts if o["ref"]])
        ouverts = [x for o in ouverts if (x := carnet.prendre(o, prises.get(o["ref"], 0.0)))]
    except Injoignable as x:
        return {"lu": False, "dit": str(x), "ordres": [], "dernier": None}
    except Exception:
        logger.exception("les ordres de %s", noeud)
        return {"lu": False, "dit": "Ordres illisibles pour l'instant.", "ordres": [], "dernier": None}
    return {"lu": True, "dit": "", "dernier": dernier and {k: dernier[k] for k in ("joueur", "prix", "fin", "comment")}, "ordres": [
        {**{k: o[k] for k in ("match", "cote", "joueur", "adverse", "prix", "pose")}, "mise": round(o["reste"], 2),
         "risque": round(o["reste"] * (o["prix"] - 1), 2), "pris": round(max(0.0, 1 - o["reste"] / o["taille"]), 3)} for o in ouverts]}


def ordres() -> dict:
    noms, l = {1: "Max", 2: "Camille", 3: "Lou"} if demo_active() else caisse._comptes(), [(n, m["compte"]) for n, m in machines().items()]
    l = [(n, c) for n, c in l if c in noms]
    with ThreadPoolExecutor(3) as fils:
        vus = list(fils.map(lambda x: _ordres(x[1], x[0]), l))
    return {"comptes": [{"compte": c, "nom": noms[c], **v} for (_, c), v in zip(l, vus)]}


# ── La demonstration ──────────────────────────────────────────────────


def _demonstration(t: float) -> tuple:
    def signe(job, noeud, age, **k):
        return {"job": job, "noeud": noeud, "debut": t - age - 12, "fin": t - age, "code": 0, "lignes": None, "erreur": None, "echecs_consecutifs": 0,
                "maj": t - age, "n_tracked": None, "login_ok": None, "ao_state": None, "bankroll": None, "mail_failed": 0, "internet_ko": 0, **k}

    un = [j for j in TACHES if j not in ("orbit_search", "update_stats", "backfill_odds_all")]
    l = [signe(j, "server1", 40 + 97 * i, n_tracked=12, login_ok=1) for i, j in enumerate(un)]
    l += [signe(j, n, 60 + 50 * i, n_tracked=9, login_ok=1) for n in ("server2", "server3") for i, j in enumerate(("bet_auto", "orbit_results", "watchdog"))]
    l += [signe(j, "server2", 200) for j in ("orbit_search", "update_stats", "backfill_odds_all")]
    l += [signe("disque", f"server{i}", 3000, lignes=v) for i, v in ((1, 26), (2, 42), (3, 27))]
    a = lambda age, sujet, type_, corps="", action="": {"t": t - age, "noeud": "server1", "signal_": sujet[:8], "gravite": "⚠️", "sujet": sujet,  # noqa: E731
                                                        "type_": type_, "entree": json.dumps({"corps": corps, "action": action})}
    return l, [a(90000, "Cotes d'ouverture refusées", "alerte", "Aucune cote d'ouverture depuis 3 h.", "lire le journal"),
               a(70000, "Cotes d'ouverture refusées", "retabli"), a(5400, "Carnet muet", "alerte", "Aucun prix écrit depuis une heure.", "vérifier le disque")], [
        {"job": "orbit_results", "noeud": "server3", "t": t - 140000, "code": 2, "erreur": "TimeoutError: le site n'a pas répondu"}], {1: t - 1500, 2: t - 2400, 3: t - 9000}


def _ordres_inventes(noeud: str) -> list[str]:
    def pose(m, a, b, cote, prix, mise):
        return [f"10:00:03 - 🎾 [{m}] {a} vs {b} | Δt=12m", f"10:00:03 -   {cote} x @{prix} → 🏠 🆕 Lay @{prix}",
                f"10:00:04 - API place_bet OK — market=1.{m[-1]} sel=1 @{prix} size={mise} side=LAY"]

    l = pose("AAAAAAA1", "Corvano Z.", "Gramanti D.", "H", 2.34, 70.5) if noeud != "server3" else []
    if noeud == "server1":
        l += pose("AAAAAAA2", "Noumara K.", "Dravik T.", "A", 1.5, 120.0) + ["10:01:00 - 📋 x [AAAAAAA2] | A: liab=45.0 matché=-15 en_cours=90.0@1.5"]
    return l if l else pose("AAAAAAA3", "Rosmark I.", "Velloni P.", "H", 3.1, 12.0) + ["10:02:00 - 💾 Bet INSERT — ref=1 ID_MATCH=AAAAAAA3 bet=0 (x) lay @3.1 stake=25.2 liab=25.2"]


def _journal_invente(quoi: str) -> str:
    m = now_paris()
    dits = ["INFO Tour terminé en 3 s", "INFO 57 matchs suivis", "WARNING Page lente, nouvel essai", "INFO 12 marchés relus", "ERROR Réponse vide du site"]
    return "\n".join(f"{(m - dt.timedelta(seconds=20 * (60 - i))).strftime('%d/%m/%Y %H:%M:%S')} {quoi} {dits[(i * 7) % 5 if i % 9 == 0 else (i % 2)]}" for i in range(60))
