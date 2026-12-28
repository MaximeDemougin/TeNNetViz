"""Ou les gains se font -- et si ca veut dire quelque chose.

Remplace le panneau « Tes points forts / A surveiller », qui classait par ROI
des groupes de dix paris. Avec trente groupes, les trois premiers et les trois
derniers existent toujours, meme quand tout est du hasard.
"""

from __future__ import annotations

import streamlit as st

from affichage import nombre, pluriel
from apparence import graphiques as gr
from apparence.composants import carte, note, vide
from apparence.tableaux import tableau
from calculs import DIMENSIONS, MATCHS_MIN, segments
from config import DATA_CACHE_TTL

_VERDICTS = {"gagnant": "Au-dessus du hasard", "perdant": "En dessous du hasard",
             "hasard": "Dans le hasard", "trop peu": "Trop peu de matchs"}
_LIGNES_MAX = 16


@st.cache_data(ttl=DATA_CACHE_TTL, show_spinner=False)
def _segments(d, dimension):
    return segments(d, dimension)


def afficher(d) -> None:
    st.session_state.setdefault("pref_dimension", "Circuit")
    dimension = st.pills("Découper par", list(DIMENSIONS), key="pref_dimension",
                         label_visibility="collapsed") or "Circuit"
    colonnes = ["ID_MATCH", "Compétition", "Surface", "Type de tournoi", "Round", "Tournoi",
                "Cote", "Prédiction", "quand", "gain", "mise", "attendu"]
    s = _segments(d[[c for c in colonnes if c in d.columns]], dimension)
    if s.empty:
        vide("Rien à découper", "Cette information manque sur les paris retenus.")
        return
    montres = s.nlargest(_LIGNES_MAX, "paris", keep="first") if len(s) > _LIGNES_MAX else s
    with carte("segments", f"ROI par {dimension.lower()}",
               "la barre couvre neuf cas sur dix, le trait marque l'attendu"):
        gr.tracer(gr.fourchettes(montres.loc[montres.index.sort_values()]), "g_segments")
        juges = int((s["verdict"] != "trop peu").sum())
        sortis = int(s["verdict"].isin(["gagnant", "perdant"]).sum())
        phrase = (
            f"Une ligne grise dont la barre traverse zéro ne dit rien : le hasard suffit. "
            f"Sur {pluriel(juges, 'ligne jugée', 'lignes jugées')}, le hasard seul en ferait "
            f"sortir environ {nombre(max(juges * 0.1, 0.1), 1)} ; ici, {nombre(sortis)}. "
            "Une couleur est une piste à vérifier sur la suite, jamais une règle de pari.")
        if juges == 0:
            phrase = (f"Aucune catégorie n'a encore {MATCHS_MIN} matchs : trop tôt pour comparer.")
        note(phrase)
    with carte("segments_table", "Le détail"):
        t = s.assign(verdict=s["verdict"].map(_VERDICTS))[[
            "categorie", "paris", "mise", "gain", "attendu", "roi", "bas", "haut",
            "roi_attendu", "taux", "cote", "verdict"]]
        t.columns = [dimension, "Paris", "Mises", "Gains", "Attendu", "ROI", "ROI, bas",
                     "ROI, haut", "ROI attendu", "Gagnés", "Cote moyenne", "Lecture"]
        tableau(t, f"t_segments_{dimension}",
                {"Paris": "nombre", "Mises": "mise", "Gains": "argent", "Attendu": "argent",
                 "ROI": "pourcent", "ROI, bas": "pourcent", "ROI, haut": "pourcent",
                 "ROI attendu": "pourcent", "Gagnés": "part", "Cote moyenne": "cote"},
                colorer=("Gains", "ROI"), export=f"segments_{dimension}.csv")
