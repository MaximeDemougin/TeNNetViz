"""Qui entre. Pour l'instant : la demonstration, et elle seule.

La vraie connexion attend une decision : les mots de passe de la base sont des
MD5 sans sel, qu'on ne met pas derriere un site ouvert a tous. Tant que ce
n'est pas regle, le serveur REFUSE de demarrer sur la vraie base.
"""

from __future__ import annotations

import hmac
import os
import secrets
import time
from collections import defaultdict, deque

from itsdangerous import BadSignature, URLSafeTimedSerializer

from demo import active as demo_active

COOKIE = "tennet"
DUREE_S = 12 * 3600
IDENTIFIANT_DEMO, PASSE_DEMO = "demo", "demo"
ESSAIS_MAX, ESSAIS_S = 8, 60.0


class Refus(Exception):
    pass


def verifier_le_mode() -> None:
    if not demo_active():
        raise RuntimeError(
            "Ce site ne tourne que sur la base fictive pour l'instant : lance-le avec "
            "TENNETVIZ_DEMO=1. La connexion aux vrais comptes n'est pas encore ecrite.")


_signe = URLSafeTimedSerializer(os.getenv("TENNETVIZ_SECRET") or secrets.token_urlsafe(32),
                                salt="session")
_essais: dict[str, deque] = defaultdict(deque)


def _trop_d_essais(adresse: str) -> bool:
    vus, m = _essais[adresse], time.monotonic()
    while vus and m - vus[0] > ESSAIS_S:
        vus.popleft()
    return len(vus) >= ESSAIS_MAX


def entrer(identifiant: str, passe: str, adresse: str) -> str:
    """Rend le jeton de session, ou leve `Refus` avec la phrase a afficher."""
    if _trop_d_essais(adresse):
        raise Refus("Trop d'essais. Attends une minute.")
    # Les DEUX comparaisons, toujours, et a temps constant : la duree de la
    # reponse ne dit pas si l'identifiant existe.
    bon = hmac.compare_digest(identifiant.strip().lower().encode(), IDENTIFIANT_DEMO.encode())
    bon &= hmac.compare_digest(passe.encode(), PASSE_DEMO.encode())
    if not bon:
        _essais[adresse].append(time.monotonic())
        raise Refus("Identifiant ou mot de passe incorrect.")
    _essais.pop(adresse, None)
    return _signe.dumps({"compte": 1, "nom": IDENTIFIANT_DEMO})


def lire(jeton: str | None) -> dict | None:
    if not jeton:
        return None
    try:
        return _signe.loads(jeton, max_age=DUREE_S)
    except BadSignature:
        return None
