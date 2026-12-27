"""Les joueurs sur lesquels on a parie."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from affichage import argent, circuit, cote, date_courte, nombre, pourcent, sens
from apparence import graphiques as gr
from apparence.composants import carte, mesure, mesures, note, vide
from apparence.tableaux import tableau
from calculs import joueurs, synthese


def afficher(d) -> None:
    t = joueurs(d)
    gagnants = int((t["gain"] > 0).sum())
    with st.container(horizontal=True, vertical_alignment="bottom"):
        cherche = st.text_input("Chercher un joueur", key="joueur_cherche",
                                placeholder="Nom", width=280)
        plus = int(t["paris"].max())
        # Les premiers jours d'une saison, personne n'a trois paris.
        minimum = st.number_input("Au moins (paris)", 1, max(plus, 1),
                                  min(3, plus), key="joueur_min", width=170)
    vus = t[t["paris"] >= minimum]
    if cherche:
        vus = t[t["joueur"].str.contains(cherche, case=False, regex=False, na=False)]
    if vus.empty:
        vide("Aucun joueur ne correspond", "Raccourcis le nom ou baisse le nombre de paris.")
        return
    gauche, droite = st.columns([5, 6], gap="medium")
    with gauche, carte("nuage", "Gains selon le nombre de paris"):
        gr.tracer(gr.nuage_joueurs(vus, 430), "g_joueurs")
        note(f"{nombre(gagnants)} joueurs sur {nombre(len(t))} sont gagnants. Avec si peu de "
             "paris par joueur, ce classement raconte la saison ; il ne dit pas sur qui parier.")
    with droite, carte("joueurs", "Tous les joueurs", "choisis une ligne pour ouvrir le joueur"):
        montre = pd.DataFrame({
            "Joueur": vus["joueur"], "Circuit": vus["circuit"].map(circuit),
            "Paris": vus["paris"], "Gagnés": vus["taux"], "Mises": vus["mise"],
            "Gains": vus["gain"], "ROI": vus["roi"], "Attendu": vus["attendu"],
        }).reset_index(drop=True)
        i = tableau(montre, "t_joueurs", {
            "Paris": "nombre", "Gagnés": "part", "Mises": "mise", "Gains": "argent",
            "ROI": "pourcent", "Attendu": "argent"}, colorer=("Gains", "ROI"),
            selection=True, hauteur=470, export="joueurs.csv")
    if i is not None:
        _un_joueur(d, str(montre.iloc[i]["Joueur"]))


def _un_joueur(d, nom: str) -> None:
    p = d[d["player_bet"] == nom].reset_index(drop=True)
    s = synthese(p)
    with carte("un_joueur", nom, f"dernier pari le {date_courte(p['quand'].iloc[-1], True)}"):
        mesures(
            mesure("Gains", argent(s["gain"], signe=True),
                   f"attendu {argent(s['attendu'], signe=True)}", sens(s["gain"])),
            mesure("ROI", pourcent(s["roi"], 1, True), "", sens(s["roi"])),
            mesure("Paris", nombre(s["paris"]), f"{nombre(s['gagnes'])} gagnés"),
            mesure("Cote moyenne", cote(p["Cote"].mean())), nue=True)
        gauche, droite = st.columns([1, 1], gap="medium")
        with gauche:
            gr.tracer(gr.courbe(p, "pari", ruban=False, hauteur=260), "g_un_joueur")
        with droite:
            t = p.iloc[::-1][["Date", "Match", "Tournoi", "Score", "Cote", "gain"]]
            t = t.rename(columns={"gain": "Gain"})
            tableau(t, "t_un_joueur", {"Cote": "cote", "Gain": "argent"}, colorer=("Gain",),
                    colonnes={"Date": st.column_config.DatetimeColumn(format="DD/MM/YY")},
                    hauteur=260)
