"""Les depots et les retraits, reperes par le solde.

Personne ne les note : ni la base, ni le robot. Mais le robot ecrit le solde de
chaque compte (`FootNet.Users.bankroll`) ; le site le releve chaque minute, a
cote (`caisse.db`), jamais dans la base. Un mouvement se reconnait a DEUX signes :

- le solde saute d'un coup ;
- et il RESTE decale, une fois les gains des paris retires. Un pari pose puis
  rendu fait sauter le solde aussi, mais il revient.

Sous `SEUIL`, un mouvement ressemble trop au va-et-vient des paris : on n'en dit
rien. Il apparait une demi-journee apres, le temps de voir que le decalage tient.

Mesure le 29/12/2026 sur trois comptes et trois mois de vrais soldes : aucun faux
mouvement ; parmi ceux qu'on y glisse, 21 sur 24 retrouves a l'euro et a l'heure
pour 1 000 euros, environ deux sur trois pour 300 a 500.
"""

from __future__ import annotations

import calendar
import datetime as dt
import itertools
import logging
import math
import os
import sqlite3
import threading
import time
from pathlib import Path

import numpy as np
import pandas as pd

import memoire
from config import BDD_TENNIS, BDD_USERS
from demo import active as demo_active
from utils import now_paris

logger = logging.getLogger(__name__)
#: Mesure sur trois comptes, d'octobre a decembre 2026 : sans mouvement, le
#: decalage ne depasse jamais 214 euros.
SEUIL = 250.0
COMMISSION = 0.97
#: Combien de fois le tremblement du niveau il faut depasser.
TREMBLE = 3.0
#: Sous cet ecart moyen, en euros, deux heures possibles se valent.
PLAT = 12.0
#: On compare les cinq jours d'avant aux cinq jours d'apres.
FENETRE_COURTE, SEUIL_COURT = pd.Timedelta(2, "D"), 1000.0
FENETRE, RECUL, CALME = pd.Timedelta(5, "D"), pd.Timedelta(6, "h"), pd.Timedelta(12, "h")

_TABLES = """
CREATE TABLE IF NOT EXISTS soldes (compte INTEGER, t TEXT, solde REAL, PRIMARY KEY (compte, t)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS corrections (compte INTEGER, t TEXT, montant REAL, PRIMARY KEY (compte, t)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS frais (id INTEGER PRIMARY KEY, compte INTEGER, nom TEXT, montant REAL, chaque TEXT, debut TEXT, fin TEXT);
CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY, de INTEGER, vers INTEGER, montant REAL, jour TEXT);
CREATE TABLE IF NOT EXISTS seuls (compte INTEGER, t TEXT, PRIMARY KEY (compte, t)) WITHOUT ROWID;
"""


# ── Le fichier ────────────────────────────────────────────────────────


def chemin() -> str:
    return os.getenv("TENNETVIZ_CAISSE") or str(Path.home() / ".local" / "share" / "tennetviz" / "caisse.db")


_verrou = threading.RLock()
_ouverts: dict[str, sqlite3.Connection] = {}


def _base(sql: str, *p, plusieurs=None) -> list[tuple]:
    ou = ":memory:" if demo_active() else chemin()
    with _verrou:
        if ou not in _ouverts:
            if ou != ":memory:":
                Path(ou).parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                os.close(os.open(ou, os.O_CREAT | os.O_RDWR, 0o600))
                os.chmod(ou, 0o600)
            c = _ouverts[ou] = sqlite3.connect(ou, check_same_thread=False, timeout=10)
            if ou != ":memory:":
                c.execute("PRAGMA journal_mode=WAL")
            c.executescript(_TABLES)
        c = _ouverts[ou]
        with c:
            return (c.executemany(sql, plusieurs) if plusieurs is not None else c.execute(sql, p)).fetchall()


# ── Relever ───────────────────────────────────────────────────────────

_dernier: dict[int, float] = {}


def noter(compte: int, t: pd.Timestamp, solde: float) -> bool:
    """Un solde, s'il a change. Zero n'est pas un solde : c'est une lecture ratee."""
    if not math.isfinite(solde) or solde <= 0:
        return False
    if compte not in _dernier:
        vu = _base("SELECT solde FROM soldes WHERE compte = ? ORDER BY t DESC LIMIT 1", compte)
        _dernier[compte] = vu[0][0] if vu else -1.0
    if abs(_dernier[compte] - solde) < 0.005:
        return False
    _base("INSERT OR REPLACE INTO soldes VALUES (?, ?, ?)", compte, t.strftime("%Y-%m-%dT%H:%M:%S"), round(solde, 2))
    _dernier[compte] = solde
    return True


def relever() -> None:
    from db_utils.db_utils import read_sql_query
    from web.serveur import acces

    admis, m = acces.comptes_admis(), pd.Timestamp(now_paris()).tz_localize(None)
    for r in read_sql_query(BDD_USERS, "SELECT ID_USER, bankroll FROM Users").to_dict("records"):
        if (admis is None or int(r["ID_USER"]) in admis) and r["bankroll"] is not None:
            noter(int(r["ID_USER"]), m, float(r["bankroll"]))


def surveiller(chaque: float = 60.0) -> None:
    """Dans son fil, tant que le site tourne. Une base muette ne l'arrete pas."""
    muette = False
    while True:
        try:
            relever()
            muette = False
        except Exception:
            if not muette:
                logger.warning("le solde n'a pas pu etre releve ; nouvel essai chaque minute", exc_info=True)
            muette = True
        time.sleep(chaque)


# ── Reperer ───────────────────────────────────────────────────────────


def reperer(soldes: pd.Series, gains: pd.Series) -> list[dict]:
    """`soldes` : le solde, par instant. `gains` : le net de chaque pari, a l'heure
    ou il s'est regle. Rend les mouvements, du plus ancien au plus recent."""
    s = soldes.sort_index()
    if len(s) < 8:
        return []
    # Au plus haut de six heures, peu d'argent est engage : c'est le vrai niveau.
    # Un solde qui ne bouge pas n'est pas releve : on le prolonge.
    haut = s.resample("6h").max()
    haut = haut.fillna(s.resample("6h").last().ffill())
    cumul = gains.groupby(level=0).sum().sort_index().cumsum() if len(gains) else pd.Series(dtype=float)
    fins = haut.index + RECUL
    niveau = haut - (cumul.reindex(cumul.index.union(fins)).ffill().reindex(fins).fillna(0.0).to_numpy() if len(cumul) else 0.0)
    sauts = s.diff()
    sauts = sauts[(sauts.abs() >= SEUIL * 0.8) & (s.index[-1] - sauts.index >= CALME)]
    x, n, fins = niveau.index.to_numpy(), niveau.to_numpy().astype(float), fins.to_numpy()
    # Pour chaque saut, les tranches de six heures ENTIERES d'avant, et celles d'apres.
    ts = sauts.index.to_numpy()
    a1, b0 = np.searchsorted(x, ts - RECUL.to_timedelta64(), "right"), np.searchsorted(x, ts)
    trouves, pris = [], set()
    while True:
        # Cinq jours ; et si rien n'en sort, deux : deux gros mouvements rapproches
        # se cachent l'un l'autre sur une longue fenetre.
        for fenetre, seuil in ((FENETRE, SEUIL), (FENETRE_COURTE, SEUIL_COURT)):
            marches, bons = {}, []
            a0, b1 = np.searchsorted(x, ts - fenetre.to_timedelta64()), np.searchsorted(x, ts + fenetre.to_timedelta64())
            for k in range(len(ts)):
                if a1[k] - a0[k] < 2 or b1[k] - b0[k] < 2:
                    continue
                cle, saut = (a0[k], a1[k], b0[k], b1[k]), float(sauts.iloc[k])
                if cle not in marches:
                    a, b = n[a0[k]:a1[k]], n[b0[k]:b1[k]]
                    # Plus on engage, plus le niveau tremble : il faut alors un plus grand ecart.
                    bruit = max(float(np.median(np.abs(v - np.median(v)))) for v in (a, b))
                    marches[cle] = float(np.median(b) - np.median(a)), max(seuil, TREMBLE * bruit)
                marche, plancher = marches[cle]
                if k not in pris and abs(marche) >= plancher and abs(marche - saut) <= max(150.0, 0.15 * abs(saut)):
                    # L'heure : celle qui laisse le niveau le plus plat des deux cotes.
                    autour = slice(a0[k], b1[k])
                    plat = n[autour] - np.where(fins[autour] > ts[k], saut, 0.0)
                    # Personne ne retire 3 271,43 euros : un compte rond passe devant.
                    rond = abs(saut / 10 - round(saut / 10)) < 0.001
                    bons.append((float(np.mean(np.abs(plat - np.median(plat)))), not rond, abs(marche - saut), k, saut))
            if bons:
                break
        if not bons:
            break
        # A quelques euros pres, « le plus plat » ne departage plus : le compte rond, si.
        mieux = min(bons)[0]
        pas_rond, _, k, saut = min(b[1:] for b in bons if b[0] <= mieux + PLAT)
        pris.add(k)
        trouves.append({"t": sauts.index[k], "avant": s.index[s.index.get_loc(sauts.index[k]) - 1], "montant": round(saut) if pas_rond else round(saut / 10) * 10, "exact": not pas_rond})
        # On l'efface du niveau, pour voir s'il en cachait un autre.
        n = n - np.where(fins > ts[k], saut, 0.0)
    return sorted(trouves, key=lambda m: m["t"])


# ── Repondre ──────────────────────────────────────────────────────────


def _soldes(compte: int) -> pd.Series:
    l = _base("SELECT t, solde FROM soldes WHERE compte = ? ORDER BY t", compte)
    return pd.Series([x[1] for x in l], index=pd.to_datetime([x[0] for x in l]), dtype=float)


def _gains(compte: int, depuis: pd.Timestamp) -> pd.Series:
    """Tout ce qui s'est regle sur le compte OrbitX, meme pose a la main."""
    from db_utils.db_utils import read_sql_query

    d = read_sql_query(BDD_TENNIS, "SELECT marketStartDate AS t, profit FROM Orbitx_bets WHERE ID_USER = :compte "
                       "AND marketStartDate >= :depuis AND profit IS NOT NULL",
                       params={"compte": compte, "depuis": (depuis - pd.Timedelta(1, "D")).to_pydatetime()})
    p = d["profit"].astype(float)
    return pd.Series(np.where(p > 0, p * COMMISSION, p), index=pd.to_datetime(d["t"]) + pd.Timedelta(2, "h"), dtype=float)


def _demonstration(compte: int) -> tuple[pd.Series, pd.Series]:
    import data

    d = data._prepare_bets_data_cached(compte, True, None)
    g = pd.Series(d["Gains net"].astype(float).to_numpy(), index=pd.to_datetime(d["Date"])).sort_index()
    s = 4000 + g.groupby(level=0).sum().cumsum()
    s = s[s.index >= s.index[-1] - pd.Timedelta(120, "D")]
    a, b = s.index[len(s) // 3], s.index[2 * len(s) // 3]
    s = s + np.where(s.index > a, 1500, 0) - np.where(s.index > b, 1000, 0)
    for t, v in ((a, 1500), (b, -1000)):
        s.loc[t + pd.Timedelta(1, "min")] = s[t] + v
    return s.sort_index(), g


@memoire.cache_data(ttl=300)
def _calculer(compte: int) -> dict:
    if demo_active():
        s, g = _demonstration(compte)
    else:
        s = _soldes(compte)
        if len(s):  # un solde qui ne bouge plus n'est pas releve : il vaut toujours
            s.loc[max(pd.Timestamp(now_paris()).tz_localize(None), s.index[-1])] = s.iloc[-1]
        g = _gains(compte, s.index[0]) if len(s) else pd.Series(dtype=float)
    if s.empty:
        return {"depuis": None, "solde": None, "courbe": [], "mouvements": []}
    jours = s.resample("D").max().ffill()
    return {"depuis": s.index[0].strftime("%Y-%m-%dT%H:%M"), "solde": round(float(s.iloc[-1]), 2),
            "courbe": [[t.strftime("%Y-%m-%d"), round(float(v), 2)] for t, v in jours.items()],
            "mouvements": [{**m, **{k: m[k].strftime("%Y-%m-%dT%H:%M:%S") for k in ("t", "avant")}} for m in reperer(s, g)]}


def _reperes(compte: int) -> list[dict]:
    """Ceux que le solde montre, avec leurs corrections."""
    corriges = dict(_base("SELECT t, montant FROM corrections WHERE compte = ?", compte))
    return [{**m, "montant": corriges.get(m["t"], m["montant"]), "corrige": m["t"] in corriges, "sens": 1 if m["montant"] > 0 else -1,
             "exact": m["exact"] or m["t"] in corriges} for m in _calculer(compte)["mouvements"]]


# ── Les transferts ────────────────────────────────────────────────────
#
# Entre deux comptes du site, l'un perd ce que l'autre recoit : ce n'est ni un
# depot ni un retrait. Le site les rapproche seul quand les deux soldes le
# montrent. Sinon -- robot a l'arret, argent passe par la banque, une partie
# renvoyee aussitot -- on le NOTE, et le mouvement du solde qu'il explique
# s'efface derriere lui.

ECART_JOURS = pd.Timedelta(3, "D")


def _comptes() -> dict[int, str]:
    if demo_active():
        return {1: "demo", 2: "Camille"}
    from web.serveur import acces

    dits = dict(x.split("=", 1) for x in os.getenv("TENNETVIZ_PRENOMS", "").split(",") if "=" in x)
    return {c["compte"]: dits.get(str(c["compte"]), c["nom"]).strip() for c in acces.comptes()}


def rapprocher(par_compte: dict[int, list[dict]], seuls=frozenset()) -> dict[tuple[int, str], int]:
    """(compte, t) -> l'autre compte. Les plus proches dans le temps d'abord, et un
    mouvement ne sert qu'une fois."""
    l = [(c, m, pd.Timestamp(m["t"])) for c, ms in par_compte.items() for m in ms if m["montant"] and (c, m["t"]) not in seuls]
    paires = sorted((abs(t - u), c, m["t"], d, n["t"]) for c, m, t in l for d, n, u in l
                    if c < d and m["montant"] * n["montant"] < 0 and abs(t - u) <= ECART_JOURS
                    and abs(m["montant"] + n["montant"]) <= max(60.0, 0.02 * abs(m["montant"])))
    vus: dict[tuple[int, str], int] = {}
    for _, c, t, d, u in paires:
        if (c, t) not in vus and (d, u) not in vus:
            vus[c, t], vus[d, u] = d, c
    return vus


def expliquer(reperes: list[dict], notes: list[dict]) -> tuple[set[str], set[int]]:
    """Les mouvements du solde deja dits par une note, ou par plusieurs ensemble."""
    dits, servis = set(), set()
    for m in reperes:
        a, t = pd.Timestamp(m["avant"]) - pd.Timedelta(5, "D"), pd.Timestamp(m["t"]) + pd.Timedelta(1, "D")
        la = [n for n in notes if n["id"] not in servis and a <= pd.Timestamp(n["jour"]) <= t][:8]
        choix = [(k, abs(sum(n["montant"] for n in c) - m["montant"]), [n["id"] for n in c])
                 for k in range(1, len(la) + 1) for c in itertools.combinations(la, k)]
        choix = [c for c in choix if m["montant"] and c[1] <= max(60.0, 0.05 * abs(m["montant"]))]
        if choix:
            dits.add(m["t"])
            servis.update(min(choix)[2])
    return dits, servis


def _notes(compte: int) -> list[dict]:
    return [{"id": i, "jour": j, "montant": x if vers == compte else -x, "avec": de if vers == compte else vers}
            for i, de, vers, x, j in _base("SELECT id, de, vers, montant, jour FROM notes WHERE de = ? OR vers = ? ORDER BY jour, id", compte, compte)]


def caisse(compte: int) -> dict:
    noms = _comptes()
    qui = {compte: None} if demo_active() else noms
    # Pour chacun : ce que ses notes n'expliquent pas. C'est cela qu'on rapproche.
    notes, reste, servis = {}, {}, {}
    for c in {*qui, compte}:
        l = _reperes(c)
        notes[c] = _notes(c)
        dits, servis[c] = expliquer(l, notes[c])
        reste[c] = [m for m in l if m["t"] not in dits]
    avec = rapprocher(reste, frozenset(_base("SELECT compte, t FROM seuls")))
    nom = lambda c: noms.get(c, "un autre compte")  # noqa: E731
    l = [{**{k: v for k, v in m.items() if k != "avant"}, "id": None, "avec": nom(avec[compte, m["t"]]) if (compte, m["t"]) in avec else None}
         for m in reste[compte]]
    l += [{"id": n["id"], "t": n["jour"], "montant": n["montant"], "exact": True, "corrige": False, "sens": 1 if n["montant"] > 0 else -1,
           "avec": nom(n["avec"]) if n["avec"] is not None else None, "vu": n["id"] in servis[compte]} for n in notes[compte]]
    l.sort(key=lambda m: m["t"])
    return {**_calculer(compte), "mouvements": l, "autres": [{"compte": c, "nom": n} for c, n in noms.items() if c != compte],
            "depose": sum(m["montant"] for m in l if m["montant"] > 0 and not m["avec"]),
            "retire": -sum(m["montant"] for m in l if m["montant"] < 0 and not m["avec"]),
            "transferts": sum(m["montant"] for m in l if m["avec"]), **frais(compte)}


def noter_un_mouvement(compte: int, quoi: str, montant: float, jour: dt.date, avec: int | None) -> dict:
    """« depot », « retrait », « recu » de quelqu'un, « envoye » a quelqu'un. Un
    transfert se note une fois : il apparait chez les deux."""
    from web.serveur.acces import Refus

    if quoi in ("recu", "envoye"):
        if avec == compte or avec not in _comptes():
            raise Refus("Choisis avec qui.", 400)
    else:
        avec = None
    if jour > now_paris().date():
        raise Refus("Cette date n'est pas encore passée.", 400)
    de, vers = (avec, compte) if quoi in ("depot", "recu") else (compte, avec)
    with _verrou:
        if _base("SELECT COUNT(*) FROM notes WHERE de = ? OR vers = ?", compte, compte)[0][0] >= 500:
            raise Refus("Trop de mouvements notés.", 400)
        if avec is not None and _base("SELECT 1 FROM notes WHERE de = ? AND vers = ? AND montant = ? AND jour = ?", de, vers, round(montant, 2), jour.isoformat()):
            raise Refus("Ce transfert est déjà noté.", 400)
        _base("INSERT INTO notes (de, vers, montant, jour) VALUES (?, ?, ?, ?)", de, vers, round(montant, 2), jour.isoformat())
    return caisse(compte)


def retirer_un_mouvement(compte: int, ident: int) -> dict:
    """L'un ou l'autre peut l'effacer : il disparait chez les deux."""
    _base("DELETE FROM notes WHERE id = ? AND (de = ? OR vers = ?)", ident, compte, compte)
    return caisse(compte)


def separer(compte: int, t: str) -> dict:
    """Deux montants egaux par hasard : ce n'est pas un transfert."""
    if t in [m["t"] for m in _calculer(compte)["mouvements"]]:
        _base("INSERT OR IGNORE INTO seuls VALUES (?, ?)", compte, t)
    return caisse(compte)


def corriger(compte: int, t: str, montant: float | None) -> dict:
    """Le vrai montant d'un mouvement ; 0 : ce n'en est pas un ; rien : on oublie
    la correction. Seulement ceux que le site a reperes."""
    if t not in [m["t"] for m in _calculer(compte)["mouvements"]]:
        from web.serveur.acces import Refus

        raise Refus("Ce mouvement n'est plus dans la liste.", 404)
    if montant is None:
        _base("DELETE FROM corrections WHERE compte = ? AND t = ?", compte, t)
    else:
        _base("INSERT OR REPLACE INTO corrections VALUES (?, ?, ?)", compte, t, round(montant, 2))
    return caisse(compte)


# ── Les frais ─────────────────────────────────────────────────────────

FRAIS_MAX = 200
_MOIS = {"mois": 1, "an": 12}


def echeances(f: dict, jusque: dt.date) -> list[str]:
    """Les jours ou ce frais a ete paye, jusqu'a aujourd'hui. Un abonnement pris
    le 31 se paie le 28 en fevrier, et de nouveau le 31 en mars."""
    debut = dt.date.fromisoformat(f["debut"])
    fin = min(jusque, dt.date.fromisoformat(f["fin"])) if f["fin"] else jusque
    if f["chaque"] == "fois":
        return [f["debut"]] if debut <= jusque else []
    out, k = [], 0
    while True:
        an, mois = divmod(debut.year * 12 + debut.month - 1 + k * _MOIS[f["chaque"]], 12)
        j = dt.date(an, mois + 1, min(debut.day, calendar.monthrange(an, mois + 1)[1]))
        if j > fin:
            return out
        out.append(j.isoformat())
        k += 1


def frais(compte: int) -> dict:
    """Les frais notes, et chaque paiement : le navigateur les additionne par saison."""
    cles, m = ("id", "nom", "montant", "chaque", "debut", "fin"), now_paris().date()
    l = [dict(zip(cles, x)) for x in _base(
        "SELECT id, nom, montant, chaque, debut, fin FROM frais WHERE compte = ? ORDER BY debut DESC, id DESC", compte)]
    return {"frais": l, "paiements": sorted([j, f["montant"], f["id"]] for f in l for j in echeances(f, m))}


def noter_un_frais(compte: int, f: dict) -> dict:
    """Ajoute, ou remplace si `id` est donne -- seulement parmi les siens."""
    from web.serveur.acces import Refus

    if not f["nom"].strip():
        raise Refus("Donne un nom à ce frais.", 400)
    if f["fin"] and (f["chaque"] == "fois" or f["fin"] < f["debut"]):
        raise Refus("La fin doit venir après le début.", 400)
    v = (f["nom"].strip(), round(f["montant"], 2), f["chaque"], f["debut"].isoformat(), f["fin"].isoformat() if f["fin"] else None)
    with _verrou:
        if f["id"] is None:
            if _base("SELECT COUNT(*) FROM frais WHERE compte = ?", compte)[0][0] >= FRAIS_MAX:
                raise Refus("Trop de frais notés : retires-en un.", 400)
            _base("INSERT INTO frais (compte, nom, montant, chaque, debut, fin) VALUES (?, ?, ?, ?, ?, ?)", compte, *v)
        elif not _base("UPDATE frais SET nom = ?, montant = ?, chaque = ?, debut = ?, fin = ? WHERE id = ? AND compte = ? RETURNING id",
                       *v, f["id"], compte):
            raise Refus("Ce frais n'est plus dans la liste.", 404)
    return caisse(compte)


def retirer_un_frais(compte: int, ident: int) -> dict:
    _base("DELETE FROM frais WHERE id = ? AND compte = ?", ident, compte)
    return caisse(compte)
