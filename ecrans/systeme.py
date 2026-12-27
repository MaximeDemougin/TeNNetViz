"""Système : est-ce que la machine tourne."""

from affichage import presentation
from apparence.composants import tete, vide
from session import choisir_vue, exiger_connexion
from vues import cotes, couverture, explorer, sante

exiger_connexion()

tete("Système")
if presentation():
    vide("Cette page est masquée en mode présentation",
         "Coupe le mode présentation dans le menu « Affichage » pour la retrouver.")
else:
    vue = choisir_vue({"sante": "Santé", "cotes": "Cotes OrbitX", "couverture": "Couverture OrbitX",
                       "explorer": "Exploration libre"}, "systeme")
    {"sante": sante, "cotes": cotes, "couverture": couverture, "explorer": explorer}[vue].afficher()
