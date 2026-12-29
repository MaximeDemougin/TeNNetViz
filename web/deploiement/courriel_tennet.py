"""Envoie UN email du site par le compte Gmail de TeNNetPy, deja autorise.

A lancer avec le Python de TeNNetPy (il a les bibliotheques de Google) : c'est la
commande `TENNETVIZ_COURRIEL`. Le message arrive en JSON sur l'entree. Rien ne
s'ecrit dans l'arbre de TeNNetPy, hors le jeton Gmail qu'il renouvelle lui-meme.
"""

import json
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.expanduser(os.environ.get("TENNETPY", "~/Documents/TeNNetPy")))
m = json.load(sys.stdin)

from Prod.Utils.mail_functions import send_mail  # noqa: E402

sys.exit(0 if send_mail(m["sujet"], message_text=m["texte"], html_body=m["html"], mail_to=m["a"],
                        from_name="TeNNet") else 1)
