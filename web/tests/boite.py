"""La boite aux lettres des tests : la commande `TENNETVIZ_COURRIEL` qui garde
les messages dans un fichier au lieu de les envoyer."""

import json
import os
import sys

with open(os.environ["BOITE"], "a", encoding="utf-8") as f:
    f.write(json.dumps(json.load(sys.stdin)) + "\n")
