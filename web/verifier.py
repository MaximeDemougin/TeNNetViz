"""Le site tient-il sur la vraie base ? A lancer une fois avant la mise en service.

    python -m web.verifier            # le compte 1
    python -m web.verifier 8

Tout est en lecture. Rien de ce qui s'affiche n'est confidentiel : des nombres
de lignes, des durees, des noms de colonnes ; ni montant, ni joueur, ni adresse,
ni mot de passe. La sortie peut donc se copier telle quelle.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
import re
import sys
import time


def _titre(e: BaseException) -> str:
    """L'erreur, sans ce qu'elle citerait : adresses et comptes entre apostrophes."""
    brut = str(getattr(e, "orig", None) or e).splitlines()[0] if str(e) else ""
    return f"{type(e).__name__} : {re.sub(chr(39) + '[^' + chr(39) + ']*' + chr(39), '***', brut)[:160]}"


def _vides(lignes: list[dict]) -> list[str]:
    """Les colonnes vides PARTOUT : souvent un nom qui a change dans la base."""
    return [c for c in lignes[0] if all(x.get(c) in (None, "") for x in lignes)] if lignes else []


def main(compte: int) -> int:
    from web.serveur import acces

    acces.verifier_le_mode()
    from demo import active

    if active():
        print("TENNETVIZ_DEMO est mis : c'est la base fictive qui repond. Retire-le.")
        return 1
    import data
    from config import BDD_TENNIS
    from db_utils.db_utils import read_sql_query
    from utils import now_paris
    from web.serveur import courriel, donnees
    from web.serveur.coffre import coffre

    logging.disable(logging.CRITICAL)
    rates = 0

    def essayer(nom, f):
        nonlocal rates
        t = time.perf_counter()
        try:
            dit, bon = f()
        except Exception as e:  # noqa: BLE001 -- on veut la liste entiere
            dit, bon = _titre(e), False
        rates += not bon
        print(f"{'ok ' if bon else 'NON'}  {nom:<26} {time.perf_counter() - t:6.2f} s   {dit}", flush=True)
        return bon

    def base():
        r = read_sql_query(BDD_TENNIS, "SELECT VERSION() AS v, NOW() AS n, @@SESSION.transaction_read_only AS l").iloc[0]
        ecart = abs((r["n"].to_pydatetime() - now_paris().replace(tzinfo=None)).total_seconds())
        dit = f"MySQL {r['v']}, lecture seule {'oui' if int(r['l']) else 'NON'}, horloge à {ecart:.0f} s de Paris"
        return dit, bool(int(r["l"])) and ecart < 300

    def comptes():
        l = acces.comptes()
        sans = [c["compte"] for c in l if not c["emails"]]
        adresses = [e.lower() for c in l for e in set(c["emails"])]
        noms = [c["nom"].lower() for c in l]
        dit = f"{len(l)} peuvent entrer"
        dit += f" ; SANS ADRESSE, donc sans code : {sans}" if sans else ", tous avec une adresse"
        if len(set(adresses)) < len(adresses):
            dit += " ; une adresse sert à deux comptes : eux se connectent par leur identifiant"
        dit += " ; DEUX COMPTES DU MÊME NOM" if len(set(noms)) < len(noms) else ""
        return dit, compte in [c["compte"] for c in l] and not sans and len(set(noms)) == len(noms)

    def emails():
        n = sum(coffre().passe(c["compte"]) is not None for c in acces.comptes())
        dit = "envoi réglé (python -m web.compte essai 1 pour l'essayer)" if courriel.regle() else "ENVOI PAS RÉGLÉ : personne ne recevra de code"
        return f"{dit}, {n} mot(s) de passe choisi(s)", courriel.regle()

    if not essayer("la base répond", base):
        print("\nLe reste attend que la base réponde.")
        return 1
    essayer("les comptes", comptes)
    essayer("les codes par email", emails)

    def paris():
        p = donnees.paris(compte, None)
        lignes = [dict(zip(p["colonnes"], x)) for x in p["lignes"]]
        n = len(data.saisons_disponibles(compte))
        dit = f"saison {p['saison']} sur {n}, {len(lignes)} paris, {len(json.dumps(p)) // 1024} Ko"
        trous = [f"{c} {sum(x[c] in (None, '') for x in lignes)}" for c in p["colonnes"]
                 if any(x[c] in (None, "") for x in lignes)]
        return dit + (f" ; sans valeur : {', '.join(trous)}" if trous else ""), bool(lignes)

    def toutes():
        p = donnees.paris(compte, "Toutes")
        return f"{len(p['lignes'])} paris, {len(json.dumps(p)) // 1024} Ko", bool(p["lignes"])

    def suivi():
        s = donnees.suivi(compte)
        json.dumps(s, allow_nan=False)
        venir = s["a_venir"]
        dit = (f"{len(s['en_cours'])} en cours, {'ILLISIBLES' if venir is None else len(venir)} à venir, "
               f"bankroll {'lue' if s['bankroll'] else 'ABSENTE'}, cotes {'datées' if s['cotes_maj'] else 'SANS DATE'}")
        v = _vides(s["en_cours"])
        return dit + (f" ; colonnes vides : {', '.join(v)}" if v else ""), venir is not None and bool(s["bankroll"])

    def fiche():
        p = donnees.paris(compte, None)
        if not p["lignes"]:
            return "aucun pari à ouvrir", True
        x = dict(zip(p["colonnes"], p["lignes"][-1]))
        f = donnees.fiche(x["id"], x["tennet"], x["circuit"])
        return f"{len(f['modele'])} avis, {len(f['marche'])} prix, {len(f['mesures'])} mesures", bool(f["modele"])

    def recits():
        from web.serveur.match import raconter
        p = donnees.paris(compte, None)
        derniers = [dict(zip(p["colonnes"], x)) for x in p["lignes"][-40:]]
        vus = [raconter(x["id"], x["circuit"], donnees.camps(x["match"])) for x in derniers]
        stats, points = (sum(bool(v[k]) for v in vus) for k in ("stats", "recit"))
        return f"des {len(vus)} derniers paris : {stats} avec les stats du match, {points} point par point", True

    def direct():
        d = donnees.direct(compte)
        return f"{len(d['en_cours'])} en cours, {len(d['finis'])} finis, {d['etat']['titre'] if d['etat'] else 'flux en ordre'}", True

    def cotes():
        c = donnees.cotes()
        return f"{len(c['marches'])} marchés suivis", True

    def collecte():
        c = donnees.collecte()
        return f"{len(c['jours'])} jours, {len(c['matchs'])} matchs", True

    def alertes():
        s = donnees.sante(compte)
        json.dumps(donnees.couverture(dt.date.today() - dt.timedelta(days=30)))
        n = s["orphelins"]
        return f"{len(s['retards'])} en retard, {'ILLISIBLES' if n is None else len(n)} sans marché", n is not None

    for nom, f in (("paris de la saison", paris), ("toutes les saisons", toutes), ("suivi du jour", suivi),
                   ("une fiche", fiche), ("les matchs racontés", recits), ("en direct", direct), ("cotes OrbitX", cotes),
                   ("collecte", collecte), ("alertes", alertes)):
        essayer(nom, f)
    print("\nTout est lisible." if not rates else f"\n{rates} point(s) à regarder.")
    return min(rates, 1)


if __name__ == "__main__":
    sys.exit(main(int(sys.argv[1]) if len(sys.argv) > 1 else 1))
