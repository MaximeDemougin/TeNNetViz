"""Les reponses du serveur, embarquees : de quoi montrer le site sans serveur.

    TENNETVIZ_DEMO=1 python -m web.demo donnees.json
    node web/client/demo.mjs donnees.json demo.html
"""

import json
import sys

from fastapi.testclient import TestClient

from web.serveur.app import app

#: Les fiches des paris regles les plus recents : toutes peseraient plusieurs Mo.
FICHES = 60


def principal(sortie: str) -> None:
    c = TestClient(app)
    c.post("/api/connexion", json={"identifiant": "demo", "passe": "demo"})

    def lire(adresse, **params):
        r = c.get(f"/api/{adresse}", params=params)
        assert r.status_code == 200, (adresse, params, r.status_code)
        return r.json()

    d = {"suivi": lire("suivi"), "direct": lire("direct"), "sante": lire("sante"), "caisse": lire("caisse"),
         "supervision": lire("supervision"), "supervision/journal": lire("supervision/journal", noeud="server1", quoi="bet_auto")}
    for s in [*d["suivi"]["saisons"], "Toutes"]:
        d[f"paris|{s}"] = lire("paris", saison=s)
    p = d["paris"] = d[f"paris|{d['suivi']['saisons'][0]}"]
    d["cotes"], d["collecte"] = lire("cotes"), lire("collecte")
    for m in d["collecte"]["matchs"][:40]:
        d[f"collecte/match|{m['ids']}"] = lire("collecte/match", ids=m["ids"])
    d["couverture"] = lire("couverture", debut=f"{p['saison']}-01-01")
    for m in d["direct"]["en_cours"] + d["direct"]["finis"]:
        d[f"direct/match|{m['event_ids']}"] = lire("direct/match", ids=m["event_ids"])
    regles = [dict(zip(p["colonnes"], x)) for x in p["lignes"][-FICHES:]]
    for o in regles + d["suivi"]["en_cours"] + d["suivi"]["a_venir"]:
        d[f"fiche|{o['id']}"] = lire("fiche", id=o["id"], tennet=o["tennet"], circuit=o["circuit"],
                                     match=o.get("match") or f"{o['a']['nom']} - {o['b']['nom']}")
    with open(sortie, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    principal(sys.argv[1])
