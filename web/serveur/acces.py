"""Qui entre.

Sur la vraie base : les memes comptes et les memes mots de passe que l'ancien
site (`FootNet.Users`). Sur la base fictive : demo / demo, et rien d'autre. Les
deux ne se melangent jamais.

Les mots de passe de la base sont des MD5 sans sel. Cela ne se voit pas d'ici
(on n'en envoie jamais), mais quiconque lirait la table retrouverait les plus
simples. Ce qui protege la porte : le nombre d'essais, compte par adresse ET
par identifiant.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import time
from collections import defaultdict, deque

from itsdangerous import BadSignature, URLSafeTimedSerializer

import memoire
from config import BDD_USERS
from demo import active as demo_active

COOKIE = "tennet"
#: Un mois : on ne retape pas son mot de passe chaque matin sur son telephone.
#: Changer le mot de passe en base ferme les sessions ouvertes (voir `lire`).
DUREE_S = int(float(os.getenv("TENNETVIZ_SESSION_JOURS", "0.5" if demo_active() else "30")) * 86400)
#: Ou vit le site : « /tennet/ » quand il partage son adresse avec un autre.
CHEMIN = "/" + os.getenv("TENNETVIZ_CHEMIN", "").strip("/")
CHEMIN = CHEMIN if CHEMIN == "/" else CHEMIN + "/"
IDENTIFIANT_DEMO, PASSE_DEMO = "demo", "demo"
#: (essais rates, secondes) avant de faire attendre.
ESSAIS_MAX, ESSAIS_S = 8, 60.0
ESSAIS_COMPTE_MAX, ESSAIS_COMPTE_S = 30, 900.0


class Refus(Exception):
    pass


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


def comptes_admis() -> set[int] | None:
    """`TENNETVIZ_COMPTES=1,8` n'ouvre qu'a ces comptes ; vide, a tous."""
    brut = os.getenv("TENNETVIZ_COMPTES", "")
    return {int(x) for x in brut.split(",") if x.strip()} or None


_SECRET = os.getenv("TENNETVIZ_SECRET") or secrets.token_urlsafe(32)
_signe = URLSafeTimedSerializer(_SECRET, salt="session")
_essais: dict[str, deque] = defaultdict(deque)


def _trop_d_essais(cle: str, maximum: int, duree: float) -> bool:
    vus, m = _essais[cle], time.monotonic()
    while vus and m - vus[0] > duree:
        vus.popleft()
    if not vus:
        del _essais[cle]
    return len(vus) >= maximum


def _compte(colonne: str, valeur) -> dict | None:
    from db_utils.db_utils import read_sql_query

    d = read_sql_query(BDD_USERS, f"SELECT ID_USER, username, password_st FROM Users WHERE {colonne} = :v",
                       params={"v": valeur})
    if d is None or len(d) != 1:
        return None  # inconnu, ou deux comptes du meme nom : personne n'entre
    r = d.iloc[0]
    ident, admis = int(r["ID_USER"]), comptes_admis()
    if admis is not None and ident not in admis:
        return None
    return {"compte": ident, "nom": str(r["username"]), "md5": str(r["password_st"] or "").strip().lower()}


def _empreinte(md5: str) -> str:
    """De quoi reconnaitre que le mot de passe a change, sans rien en dire."""
    return hmac.new(_SECRET.encode(), md5.encode(), hashlib.sha256).hexdigest()[:24]


@memoire.cache_data(ttl=300)
def _empreinte_en_base(compte: int) -> str | None:
    c = _compte("ID_USER", compte)
    return _empreinte(c["md5"]) if c else None


def _verifier(identifiant: str, passe: str) -> dict | None:
    # Les DEUX comparaisons, toujours, et a temps constant : la duree de la
    # reponse ne dit pas si l'identifiant existe.
    if demo_active():
        bon = hmac.compare_digest(identifiant.lower().encode(), IDENTIFIANT_DEMO.encode())
        bon &= hmac.compare_digest(passe.encode(), PASSE_DEMO.encode())
        return {"compte": 1, "nom": IDENTIFIANT_DEMO} if bon else None
    c = _compte("username", identifiant) if identifiant else None
    donne = hashlib.md5(passe.encode()).hexdigest()
    bon = hmac.compare_digest(donne.encode(), (c["md5"] if c else "-" * 32).encode())
    return {"compte": c["compte"], "nom": c["nom"], "e": _empreinte(c["md5"])} if bon and passe else None


def entrer(identifiant: str, passe: str, adresse: str) -> tuple[str, str]:
    """Rend (jeton de session, nom), ou leve `Refus` avec la phrase a afficher.
    Une base injoignable leve sa propre erreur : ce n'est pas un mauvais mot de passe."""
    identifiant = identifiant.strip()
    limites = ((f"a:{adresse}", ESSAIS_MAX, ESSAIS_S),
               (f"c:{identifiant.lower()}", ESSAIS_COMPTE_MAX, ESSAIS_COMPTE_S))
    if any([_trop_d_essais(*x) for x in limites]):
        raise Refus("Trop d'essais. Attends un peu avant de recommencer.")
    qui = _verifier(identifiant, passe)
    if qui is None:
        if len(_essais) > 5000:  # des milliers d'adresses : on oublie les vieilles
            m = time.monotonic()
            for cle in [c for c, v in list(_essais.items()) if not v or m - v[-1] > ESSAIS_COMPTE_S]:
                _essais.pop(cle, None)
        for cle, _, _ in limites:
            _essais[cle].append(time.monotonic())
        raise Refus("Identifiant ou mot de passe incorrect.")
    for cle, _, _ in limites:
        _essais.pop(cle, None)
    _empreinte_en_base.clear()  # un mot de passe tout juste change vaut tout de suite
    return _signe.dumps(qui), qui["nom"]


def lire(jeton: str | None) -> dict | None:
    if not jeton:
        return None
    try:
        s = _signe.loads(jeton, max_age=DUREE_S)
    except BadSignature:
        return None
    if demo_active():
        return s
    # Mot de passe change, compte retire ou plus admis : la session s'arrete.
    en_base = _empreinte_en_base(int(s["compte"]))
    return s if en_base and hmac.compare_digest(en_base, str(s.get("e", ""))) else None
