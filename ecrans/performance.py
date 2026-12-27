"""Performance : est-ce que ca marche, ou, et avec quel risque."""

from apparence.composants import tete, vide
from session import choisir_vue, exiger_connexion, nom_de_la_saison, paris_prets
from vues import calendrier, courbe, fiche, film, filtres, joueurs, modele, risque, segments

exiger_connexion()

VUES = {"courbe": "Courbe", "calendrier": "Calendrier", "segments": "Découpages",
        "joueurs": "Joueurs", "risque": "Risque", "modele": "Modèle", "film": "Film"}

tete("Performance")
vue = choisir_vue(VUES, "performance")
tous = paris_prets()
if tous.empty:
    vide(f"Aucun pari réglé : {nom_de_la_saison()}",
         "Les chiffres apparaîtront au premier match terminé. Le menu « Saison », en haut à "
         "droite, ouvre les saisons passées.")
    calendrier.comparer_les_saisons()
else:
    retenus = filtres.barre(tous)
    if retenus.empty:
        vide("Aucun pari ne correspond à ces filtres",
             "Élargis la période ou efface les filtres.")
    else:
        {"courbe": courbe, "calendrier": calendrier, "segments": segments, "joueurs": joueurs,
         "risque": risque, "modele": modele, "film": film}[vue].afficher(retenus)
        if vue == "calendrier":
            calendrier.comparer_les_saisons()
fiche.ouvrir_si_demandee()
