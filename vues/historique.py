"""Les paris regles, un par un ou regroupes dans le temps.

Tout tableau date se lit du plus recent au plus ancien, et le tri porte sur
la DATE : « 30/07 » passe avant « 05/08 » dans l'ordre alphabetique.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from affichage import circuit, date_courte, date_longue, en_unites, nom_du_mois, tour
from apparence.composants import vide
from apparence.tableaux import tableau
from calculs import par_jour, par_mois, par_semaine
from session import nom_de_la_saison, paris_prets
from vues import filtres, fiche
from vues.courbe import resume

GROUPES = ["Pari", "Jour", "Semaine", "Mois"]


def regrouper(d: pd.DataFrame, par: str) -> pd.DataFrame:
    """Le tableau groupe, la periode la plus recente en tete."""
    g = {"Jour": par_jour, "Semaine": par_semaine, "Mois": par_mois}[par](d)
    cle = {"Jour": "jour", "Semaine": "semaine", "Mois": "mois"}[par]
    g = g[g["paris"] > 0].sort_values(cle, ascending=False, kind="stable")
    plusieurs = g[cle].dt.year.nunique() > 1
    annee = [f" {t.year}" if plusieurs else "" for t in g[cle]]
    noms = {
        "Jour": lambda t: date_longue(t).capitalize(),
        "Semaine": lambda t: f"{date_courte(t)} au {date_courte(t + pd.Timedelta(days=6))}",
        "Mois": lambda t: nom_du_mois(t.month),
    }[par]
    return pd.DataFrame({
        par: [noms(t) + a for t, a in zip(g[cle], annee)], "Paris": g["paris"],
        "Mises": g["mise"], "Gains": g["gain"],
        "ROI": g["gain"] / g["mise"].replace(0, float("nan")) * 100,
        "Attendu": g["attendu"]}).reset_index(drop=True)


def afficher() -> None:
    tous = paris_prets()
    if tous.empty:
        vide(f"Aucun pari réglé : {nom_de_la_saison()}",
             "Le menu « Saison », en haut à droite, ouvre les saisons passées.")
        return
    d = filtres.barre(tous)
    if d.empty:
        vide("Aucun pari ne correspond à ces filtres", "Élargis la période ou efface les filtres.")
        return
    resume(d)
    st.session_state.setdefault("pref_groupe", "Pari")
    par = st.segmented_control("Une ligne par", GROUPES, key="pref_groupe") or "Pari"
    if par != "Pari":
        tableau(regrouper(d, par), f"t_historique_{par}",
                {"Paris": "nombre", "Mises": "mise", "Gains": "argent", "ROI": "pourcent",
                 "Attendu": "argent"}, colorer=("Gains", "ROI"), export=f"paris_par_{par}.csv")
        return
    v = d.sort_values("quand", ascending=False, kind="stable")
    t = pd.DataFrame({
        "Date": v["quand"], "Match": v["Match"], "Pari sur": v["player_bet"],
        "Score": v["Score"], "Circuit": v["Compétition"].map(circuit), "Tournoi": v["Tournoi"],
        "Tour": v["Round"].map(tour), "Surface": v["Surface"], "Cote": v["Cote"],
        "Juste": v["Prédiction"], "Avantage": (v["Cote"] / v["Prédiction"] - 1) * 100,
        "Mise": v["mise"], "Gain": v["gain"]}).reset_index(drop=True)
    fin = "" if en_unites() else "2"
    i = tableau(t, "t_historique", {
        "Cote": "cote", "Juste": "cote", "Avantage": "pourcent", "Mise": f"mise{fin}",
        "Gain": f"argent{fin}"}, colorer=("Gain",),
        selection=True, export="paris.csv",
        colonnes={"Date": st.column_config.DatetimeColumn(format="DD/MM/YY HH:mm")})
    st.caption("Coche une ligne pour ouvrir le détail du match.")
    fiche.au_choix(None if i is None else v.iloc[i], "historique", i)
