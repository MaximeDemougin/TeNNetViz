"""Les comptes du site, depuis la machine : l'issue de secours.

    python -m web.compte etat              qui peut entrer, et par ou
    python -m web.compte essai 1           envoie un email d'essai au compte 1
    python -m web.compte secours 1         un code de dix minutes, sans email
    python -m web.compte deconnecter 1     ferme toutes les sessions du compte 1

Avec les reglages du service : (set -a; . ~/.config/tennet/site.env; set +a; ...).
"""

from __future__ import annotations

import logging
import sys
import time


def main(args: list[str]) -> int:
    from web.serveur import acces, courriel
    from web.serveur.coffre import coffre

    logging.disable(logging.WARNING)
    acces.verifier_le_mode()
    quoi = args[0] if args else ""
    if quoi == "etat":
        print("emails :", "réglés" if courriel.regle() else "PAS RÉGLÉS (TENNETVIZ_COURRIEL)")
        for c in acces.comptes():
            p = coffre().passe(c["compte"])
            depuis = f"choisi il y a {(time.time() - p['change_le']) / 86400:.0f} j" if p else "pas encore choisi"
            print(f"compte {c['compte']} : {len(c['emails'])} adresse(s), mot de passe {depuis}, "
                  f"{len(coffre().appareils(c['compte']))} appareil(s) connecté(s)")
        return 0
    if quoi not in ("essai", "secours", "deconnecter") or len(args) != 2 or not args[1].isdigit():
        print(__doc__)
        return 2
    c = next((c for c in acces.comptes() if c["compte"] == int(args[1])), None)
    if c is None:
        print("Ce compte n'existe pas, ou n'est pas admis (TENNETVIZ_COMPTES).")
        return 1
    if quoi == "essai":
        if not c["emails"]:
            print("Ce compte n'a pas d'adresse dans FootNet.Users.")
            return 1
        bon = courriel.envoyer(", ".join(c["emails"]), "Essai du site TeNNet", "Les emails du site fonctionnent",
                               "Rien à faire : c'est un essai avant de mettre les codes de connexion en service.")
        print("Parti. Vérifie qu'il est bien arrivé, et pas dans les indésirables." if bon else "L'envoi a échoué.")
        return 0 if bon else 1
    if quoi == "secours":
        print(f"{acces.secours(c['compte'])}   (dix minutes, une seule fois ; à taper à la place du code reçu par email)")
        return 0
    coffre().oublier(c["compte"])
    print("Toutes ses sessions sont fermées. Il faudra un code pour revenir.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
