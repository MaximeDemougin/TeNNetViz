"""Paris : en cours, a venir, passes."""

from apparence.composants import tete
from session import choisir_vue, exiger_connexion
from vues import a_venir, en_cours, fiche, historique

exiger_connexion()

tete("Paris")
vue = choisir_vue({"en-cours": "En cours", "a-venir": "Matchs à venir",
                   "historique": "Historique"}, "paris")
{"en-cours": en_cours, "a-venir": a_venir, "historique": historique}[vue].afficher()
fiche.ouvrir_si_demandee()
