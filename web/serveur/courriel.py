"""Les emails du site : un code pour entrer, un mot quand quelque chose change.

Le site ne connait aucun service d'envoi. Il lance `TENNETVIZ_COURRIEL`, une
commande, et lui donne le message en JSON sur son entree : {"a", "sujet",
"texte", "html"}. Code 0 = parti. L'adresse et le code ne passent jamais dans les
arguments : tout le monde peut lire ceux d'un processus.

`web/deploiement/courriel_tennet.py` est cette commande pour la machine de prod.
"""

from __future__ import annotations

import html as _html
import json
import logging
import os
import shlex
import subprocess
import time

logger = logging.getLogger(__name__)
ATTENTE_S = 60
_panne: float | None = None


def regle() -> bool:
    return bool(os.getenv("TENNETVIZ_COURRIEL", "").strip())


def en_panne() -> bool:
    """Pas regle, ou le dernier envoi a echoue il y a moins d'un quart d'heure."""
    return not regle() or (_panne is not None and time.monotonic() - _panne < 900)


def _habiller(titre: str, texte: str, code: str | None) -> str:
    """Des aplats, aucune image, aucun lien : un email qui demande de cliquer
    pour se connecter apprend a cliquer sur les faux."""
    grand = (f'<div style="font-size:36px;font-weight:700;letter-spacing:8px;color:#f6f7fb;padding:18px 0">{code}</div>'
             if code else "")
    corps = "".join(f'<p style="margin:0 0 10px;color:#c2c9d8">{_html.escape(p)}</p>' for p in texte.split("\n") if p)
    return (f'<div style="background:#0c1019;padding:28px 16px;font:16px/1.5 -apple-system,Segoe UI,Roboto,Arial,sans-serif">'
            f'<div style="max-width:440px;margin:0 auto;background:#1a2030;border-radius:14px;padding:26px">'
            f'<div style="font-size:20px;font-weight:600;color:#f6f7fb">{_html.escape(titre)}</div>{grand}{corps}</div></div>')


def envoyer(a: str, sujet: str, titre: str, texte: str, code: str | None = None) -> bool:
    """Ne leve jamais : l'appelant a deja repondu a la personne."""
    global _panne
    if not regle():
        logger.error("courriel : TENNETVIZ_COURRIEL n'est pas regle, rien n'est parti")
        return False
    message = {"a": a, "sujet": sujet, "texte": f"{titre}\n\n" + (f"{code}\n\n" if code else "") + texte,
               "html": _habiller(titre, texte, code)}
    try:
        r = subprocess.run(shlex.split(os.environ["TENNETVIZ_COURRIEL"]), input=json.dumps(message), text=True,
                           capture_output=True, timeout=ATTENTE_S)
        bon, dit = r.returncode == 0, (r.stderr or "").strip().splitlines()[-1:]
    except (OSError, subprocess.TimeoutExpired) as e:
        bon, dit = False, [type(e).__name__]
    _panne = None if bon else time.monotonic()
    if not bon:
        logger.error("courriel : envoi refuse (%s)", " ".join(dit).replace(a, "***")[:200])
    return bon


def code(a: str, le_code: str, minutes: int) -> bool:
    return envoyer(a, f"{le_code}, ton code TeNNet", "Ton code pour te connecter",
                   f"Il marche {minutes} minutes, sur la page où tu l'as demandé.\n"
                   "Tu n'as rien demandé ? Ne le donne à personne, et ignore ce message : sans lui, personne n'entre.", le_code)


def passe_change(a: str, quand: str) -> bool:
    return envoyer(a, "Ton mot de passe TeNNet a changé", "Mot de passe changé",
                   f"Le {quand}. Tes autres appareils ont été déconnectés.\n"
                   "Ce n'était pas toi ? Demande un code sur la page de connexion, puis choisis un autre mot de passe : "
                   "cela met l'intrus dehors.")
