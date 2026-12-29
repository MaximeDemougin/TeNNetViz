"""Qui entre, et comment.

Trois faits a retenir :

- Un appareil INCONNU n'entre qu'avec un code recu par email. Le mot de passe
  seul ne suffit que la ou l'on est deja venu.
- L'email suffit a entrer. C'est aussi ce qui remplace « mot de passe oublie ».
- Les anciens mots de passe (MD5, `FootNet.Users`) n'ouvrent plus rien ici.
  Chacun choisit le sien, garde a part (`coffre.py`) : le site n'ecrit jamais
  dans la base.

Les noms et les adresses viennent de `FootNet.Users`, en lecture. Sur la base
fictive : demo / demo, et rien d'autre.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
import time
from collections import defaultdict, deque
from dataclasses import dataclass

import memoire
from config import BDD_USERS
from demo import active as demo_active
from web.serveur import coffre as _c
from web.serveur import courriel
from web.serveur.coffre import coffre, empreinte

COOKIE, COOKIE_APPAREIL, COOKIE_CODE = "tennet", "tennet_appareil", "tennet_code"
DUREE_S = int(float(os.getenv("TENNETVIZ_SESSION_JOURS", "0.5" if demo_active() else "30")) * 86400)
#: Un appareil qu'on n'a pas vu depuis six mois redevient inconnu.
APPAREIL_S = 180 * 86400
CODE_S, CODE_ESSAIS = 600, 5
#: Le temps, apres un code, ou l'on change son mot de passe sans donner l'ancien.
FRAIS_S = 900
#: Codes envoyes au plus : (nombre, secondes).
CODES_MAX = ((5, 900), (20, 86400))
#: Ou vit le site : « /tennet/ » quand il partage son adresse avec un autre.
CHEMIN = "/" + os.getenv("TENNETVIZ_CHEMIN", "").strip("/")
CHEMIN = CHEMIN if CHEMIN == "/" else CHEMIN + "/"
IDENTIFIANT_DEMO, PASSE_DEMO = "demo", "demo"
#: (essais rates, secondes) avant de faire attendre.
ESSAIS_MAX, ESSAIS_S = 8, 60.0
ESSAIS_COMPTE_MAX, ESSAIS_COMPTE_S = 30, 900.0
#: Mots de passe verifies par minute, tous inconnus reunis. Verifier coute expres
#: un sixieme de seconde : sans plafond, il suffirait d'en envoyer pour occuper la
#: machine. Un appareil deja venu n'est pas compte.
INCONNUS_MAX, INCONNUS_S = 60, 60.0
PASSE_MIN = 12


class Refus(Exception):
    """La phrase a afficher. `statut` : 401, ou 400 quand on est deja entre."""

    def __init__(self, phrase: str, statut: int = 401):
        super().__init__(phrase)
        self.statut = statut


@dataclass
class Suite:
    """Ce qui se passe ensuite : une session (`jeton`), ou un code a recevoir."""

    nom: str = ""
    compte: int = 0
    jeton: str | None = None
    appareil: str | None = None
    demande: str | None = None
    #: (adresse, code) a envoyer APRES avoir repondu.
    envoi: tuple[str, str] | None = None


def verifier_le_mode() -> None:
    """Sans base fictive demandee NI adresse de la vraie : on s'arrete ici, en clair."""
    if demo_active():
        return
    try:
        memoire.secrets["db_url"]
    except KeyError:
        raise RuntimeError(
            "Aucune base : donne son adresse dans TENNETVIZ_DB_URL (ou dans "
            ".streamlit/secrets.toml, comme l'ancien site), ou lance la "
            "demonstration avec TENNETVIZ_DEMO=1.") from None


# ── Les comptes ───────────────────────────────────────────────────────


def comptes_admis() -> set[int] | None:
    """`TENNETVIZ_COMPTES=1,8` n'ouvre qu'a ces comptes ; vide, a tous."""
    brut = os.getenv("TENNETVIZ_COMPTES", "")
    return {int(x) for x in brut.split(",") if x.strip()} or None


@memoire.cache_data(ttl=60)
def comptes() -> list[dict]:
    """Les comptes admis. Une poignee de lignes, relue au plus une fois par
    minute : essayer des identifiants ne fait pas travailler la base."""
    if demo_active():
        return [{"compte": 1, "nom": IDENTIFIANT_DEMO, "emails": [], "md5": ""}]
    from db_utils.db_utils import read_sql_query

    d, admis = read_sql_query(BDD_USERS, "SELECT ID_USER, username, email, password_st FROM Users"), comptes_admis()
    return [{"compte": int(r["ID_USER"]), "nom": str(r["username"] or "").strip(), "md5": str(r["password_st"] or "").strip().lower(),
             "emails": [x.strip() for x in re.split(r"[,;\s]+", str(r["email"] or "")) if "@" in x]}
            for r in d.to_dict("records") if admis is None or int(r["ID_USER"]) in admis]


def trouver(identifiant: str) -> dict | None:
    """Par nom, sinon par email. Deux comptes possibles : aucun."""
    v = identifiant.strip().lower()
    for f in (lambda c: c["nom"].lower() == v, lambda c: v in [e.lower() for e in c["emails"]]):
        vus = [c for c in comptes() if v and f(c)]
        if vus:
            return vus[0] if len(vus) == 1 else None
    return None


def _par_numero(compte: int) -> dict | None:
    return next((c for c in comptes() if c["compte"] == compte), None)


# ── Combien de fois on peut se tromper ────────────────────────────────

_essais: dict[str, deque] = defaultdict(deque)


def _trop(cle: str, maximum: int, duree: float) -> bool:
    vus, m = _essais[cle], time.monotonic()
    while vus and m - vus[0] > duree:
        vus.popleft()
    if not vus:
        del _essais[cle]
    return len(vus) >= maximum


def _limites(adresse: str, qui: str) -> tuple:
    return ((f"a:{adresse}", ESSAIS_MAX, ESSAIS_S), (f"c:{qui}", ESSAIS_COMPTE_MAX, ESSAIS_COMPTE_S))


def _verifier_les_limites(limites) -> None:
    if any([_trop(*x) for x in limites]):
        raise Refus("Trop d'essais. Attends un peu avant de recommencer.")


def _rater(limites) -> None:
    m = time.monotonic()
    if len(_essais) > 5000:  # des milliers d'adresses : on oublie les vieilles
        for cle in [c for c, v in list(_essais.items()) if not v or m - v[-1] > ESSAIS_COMPTE_S]:
            _essais.pop(cle, None)
    for cle, _, _ in limites:
        _essais[cle].append(m)


def _pardonner(limites) -> None:
    for cle, _, _ in limites:
        _essais.pop(cle, None)


# ── Entrer ────────────────────────────────────────────────────────────


def _ouvrir(c: dict, appareil: str | None, machine: str, frais: bool) -> Suite:
    b, appareil = coffre(), appareil or _c.jeton()
    b.balayer(DUREE_S, APPAREIL_S)
    b.retenir(appareil, c["compte"], machine)
    return Suite(nom=c["nom"], compte=c["compte"], appareil=appareil,
                 jeton=b.ouvrir(c["compte"], appareil, time.time() + FRAIS_S if frais else 0))


def connecter(identifiant: str, passe: str, adresse: str, appareil: str | None, machine: str) -> Suite:
    """Le mot de passe. Appareil connu : on entre ; sinon, un code part."""
    limites = _limites(adresse, identifiant.strip().lower())
    _verifier_les_limites(limites)
    if not coffre().deja_venu(appareil, APPAREIL_S):
        tous = (("tous", INCONNUS_MAX, INCONNUS_S),)
        _verifier_les_limites(tous)
        _rater(tous)
    if demo_active():
        bon = hmac.compare_digest(identifiant.strip().lower().encode(), IDENTIFIANT_DEMO.encode())
        bon &= hmac.compare_digest(passe.encode(), PASSE_DEMO.encode())
        c = comptes()[0]
    else:
        c = trouver(identifiant)
        garde = coffre().passe(c["compte"]) if c else None
        bon = _c.juste(passe, garde["passe"] if garde else None)
    if not bon:
        _rater(limites)
        raise Refus("Identifiant ou mot de passe incorrect." if demo_active() else
                    "Identifiant ou mot de passe incorrect. Celui de l'ancien site ne marche pas ici : reçois un code.")
    _pardonner(limites)
    if demo_active() or coffre().connu(appareil, c["compte"], APPAREIL_S):
        return _ouvrir(c, appareil, machine, frais=False)
    return demander(identifiant, adresse, appareil)


def demander(identifiant: str, adresse: str, appareil: str | None) -> Suite:
    """Un code par email. La reponse est la MEME que le compte existe ou non."""
    if demo_active():
        raise Refus("La démonstration n'envoie pas d'email : demo / demo.")
    limites = ((f"m:{adresse}", 10, 900.0),)
    _verifier_les_limites(limites)
    _rater(limites)
    b, c, m = coffre(), trouver(identifiant), time.time()
    pour = f"c{c['compte']}" if c else empreinte(identifiant.strip().lower())
    # Un appareil deja venu passe outre : sinon il suffirait de demander des
    # codes a la place de quelqu'un pour l'empecher d'entrer.
    if not (c and b.connu(appareil, c["compte"], APPAREIL_S)):
        for n, duree in CODES_MAX:
            if b("SELECT COUNT(*) AS n FROM codes WHERE pour = ? AND cree > ?", pour, m - duree)[0]["n"] >= n:
                raise Refus("Trop de codes demandés. Attends un quart d'heure, ou plus si ça se répète.")
    demande, code = _c.jeton(), f"{secrets.randbelow(10**6):06d}"
    # Le code ne vaut que dans le navigateur qui l'a demande : il est garde
    # melange au jeton que lui seul possede.
    b("INSERT INTO codes VALUES (?, ?, ?, ?, 0, ?, ?)", empreinte(demande), pour, c["compte"] if c else None,
      empreinte(demande + code), m, m + CODE_S)
    return Suite(demande=demande, envoi=(", ".join(c["emails"]), code) if c and c["emails"] else None)


def verifier(code: str, demande: str | None, adresse: str, appareil: str | None, machine: str) -> Suite:
    limites = ((f"a:{adresse}", ESSAIS_MAX, ESSAIS_S),)
    _verifier_les_limites(limites)
    b, m, code = coffre(), time.time(), re.sub(r"[\s-]", "", code).upper()
    # Le code de secours, donne par la machine elle-meme (`python -m web.compte`).
    vu = b("SELECT * FROM codes WHERE cle = ? AND fin > ?", "secours:" + empreinte(code), m)
    if not vu:
        # Compter et lire d'un seul geste : dix essais au meme instant en font dix.
        vu = b("UPDATE codes SET essais = essais + 1 WHERE cle = ? AND fin > ? AND essais < ? RETURNING *",
               empreinte(demande or ""), m, CODE_ESSAIS)
        if not vu:
            raise Refus("Ce code n'est plus valable. Demandes-en un autre.")
        if not hmac.compare_digest(empreinte(demande + code), vu[0]["code"]) or vu[0]["compte"] is None:
            _rater(limites)
            raise Refus("Ce n'est pas le bon code." if vu[0]["essais"] < CODE_ESSAIS else
                        "Trop d'essais sur ce code. Demandes-en un autre.")
    c = _par_numero(vu[0]["compte"])
    b("UPDATE codes SET fin = 0 WHERE cle = ?", vu[0]["cle"])  # il a servi ; il compte encore dans les quotas
    if c is None:
        raise Refus("Ce compte n'est plus admis.")
    _pardonner(limites)
    return _ouvrir(c, appareil, machine, frais=True)


def secours(compte: int) -> str:
    """Un code long, dit par la machine : pour entrer quand les emails sont en panne."""
    code = "".join(secrets.choice("ABCDEFGHJKMNPQRSTUVWXYZ23456789") for _ in range(12))
    m = time.time()
    coffre()("INSERT INTO codes VALUES (?, ?, ?, '', 0, ?, ?)", "secours:" + empreinte(code), "secours", compte, m, m + CODE_S)
    return "-".join(code[i:i + 4] for i in (0, 4, 8))


# ── Une fois dedans ───────────────────────────────────────────────────


def lire(jeton: str | None) -> dict | None:
    s = coffre().session(jeton, DUREE_S) if jeton else None
    c = _par_numero(s["compte"]) if s else None  # retire, ou plus admis : la session s'arrete
    return {"compte": c["compte"], "nom": c["nom"], "appareil": s["appareil"], "frais": s["frais"] > time.time()} if c else None


def comptes_ouverts() -> list[int]:
    """Les comptes admis qui ont une session quelque part."""
    ouverts = {r["compte"] for r in coffre()("SELECT DISTINCT compte FROM sessions WHERE cree > ?", time.time() - DUREE_S)}
    return [c["compte"] for c in comptes() if c["compte"] in ouverts]


def sortir(jeton: str | None) -> None:
    if jeton:
        coffre().fermer(jeton)


def masquer(email: str) -> str:
    nom, _, domaine = email.partition("@")
    return f"{nom[:2] if len(nom) > 3 else nom[:1]}•••@{domaine}"


def a_un_passe(compte: int) -> bool:
    return coffre().passe(compte) is not None


def mon_compte(s: dict) -> dict:
    p, c = coffre().passe(s["compte"]), _par_numero(s["compte"])
    return {"nom": s["nom"], "emails": [masquer(e) for e in c["emails"]], "frais": s["frais"],
            "passe_le": p["change_le"] if p else None, "passe_min": PASSE_MIN,
            "appareils": [{"id": a["id"], "nom": a["nom"], "vu": a["vu"], "ici": a["cle"] == s["appareil"]}
                          for a in coffre().appareils(s["compte"])]}


def _defaut(passe: str, c: dict) -> str | None:
    bas = passe.lower()
    if len(passe) < PASSE_MIN:
        return f"Trop court : {PASSE_MIN} caractères au moins. Trois ou quatre mots suffisent."
    if len(set(bas)) < 6:
        return "Trop simple : varie les caractères."
    if any(len(x) > 3 and x.lower() in bas for x in (c["nom"], *(e.split("@")[0] for e in c["emails"]))):
        return "Ne mets pas ton identifiant ni ton adresse dedans."
    if c["md5"] and hmac.compare_digest(hashlib.md5(passe.encode()).hexdigest(), c["md5"]):
        return "C'est celui de l'ancien site. Choisis-en un autre."
    return None


def changer_de_passe(s: dict, nouveau: str, actuel: str, adresse: str) -> list[str]:
    """Pose le mot de passe, deconnecte les AUTRES appareils. Rend les adresses a prevenir."""
    b, c = coffre(), _par_numero(s["compte"])
    garde = b.passe(s["compte"])
    if garde and not s["frais"]:
        limites = _limites(adresse, s["nom"].lower())
        _verifier_les_limites(limites)
        if not _c.juste(actuel, garde["passe"]):
            _rater(limites)
            raise Refus("Le mot de passe actuel n'est pas le bon.", 400)
        _pardonner(limites)
    defaut = _defaut(nouveau, c)
    if defaut is None and garde and _c.juste(nouveau, garde["passe"]):
        defaut = "C'est déjà ton mot de passe."
    if defaut:
        raise Refus(defaut, 400)
    b.poser_passe(s["compte"], nouveau)
    b.oublier(s["compte"], sauf=s["appareil"])
    return c["emails"]


def deconnecter(s: dict, ident: str | None) -> None:
    """Un appareil, ou tous les autres."""
    coffre().oublier(s["compte"], ident) if ident else coffre().oublier(s["compte"], sauf=s["appareil"])


def machine(agent: str) -> str:
    """« iPhone, Safari » : assez pour reconnaitre le sien."""
    ou = next((n for m, n in (("iPhone", "iPhone"), ("iPad", "iPad"), ("Android", "Android"), ("Windows", "Windows"),
                              ("Macintosh", "Mac"), ("CrOS", "Chromebook"), ("Linux", "Linux")) if m in agent), "Appareil")
    quoi = next((n for m, n in (("Edg", "Edge"), ("OPR/", "Opera"), ("SamsungBrowser", "Samsung"), ("Firefox", "Firefox"),
                                ("FxiOS", "Firefox"), ("CriOS", "Chrome"), ("Chrome", "Chrome"), ("Safari", "Safari")) if m in agent), "")
    return f"{ou}, {quoi}" if quoi else ou


def code_par_email(envoi: tuple[str, str] | None) -> None:
    if envoi:
        courriel.code(*envoi, CODE_S // 60)
