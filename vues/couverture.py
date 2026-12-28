"""Les joueurs que la recherche OrbitX trouve mal.

La liste est bornee au PERIMETRE de `orbit_search` : un match sans cotes, sans
prediction, en Davis Cup WG I ou programme a plus de trois heures n'a jamais
ete cherche. Le compter comme introuvable reprocherait a OrbitX un travail
qu'on ne lui a pas demande.
"""

from __future__ import annotations

import datetime as _dt

import streamlit as st

import data
from affichage import nombre
from apparence.composants import carte, mesure, mesures, note, vide
from apparence.tableaux import tableau


def afficher() -> None:
    aujourdhui = _dt.date.today()
    premier = _dt.date(aujourdhui.year, 1, 1)
    with st.container(horizontal=True, vertical_alignment="bottom"):
        debut = st.date_input("À partir du", value=premier, min_value=_dt.date(2015, 1, 1),
                              max_value=aujourdhui, format="DD/MM/YYYY", width=180)
        circuits = st.multiselect("Circuits", ["ATP", "WTA"], default=["ATP", "WTA"], width=260)
        minimum = st.number_input("Au moins (matchs)", 1, 50, 1, width=170)
    # Champ vide par l'utilisateur : Streamlit rend None.
    debut = debut or premier
    with st.spinner("Lecture de la base…"):
        df = data.load_players_betfair_coverage(debut)
        hors = data.load_orbit_search_out_of_scope_count(debut)
    st.caption(
        f"Depuis le {debut:%d/%m/%Y}, dans le périmètre `orbit_search` : {hors} match(s) en "
        "sont exclus, "
        "faute de cotes ou de prédiction, en Davis Cup WG I, ou programmés dans plus de 3 h.")
    if df is None or df.empty:
        st.warning(f"Aucune donnée disponible depuis le {debut:%d/%m/%Y}.")
        return
    if circuits:
        df = df[df["compet"].isin(circuits)]
    df = df[df["total_matches"] >= int(minimum)]
    if df.empty:
        vide("Aucun joueur ne correspond", "Élargis la période ou les circuits.")
        return
    jamais = df[df["found_matches"] == 0]
    partiels = df[(df["found_matches"] > 0) & (df["coverage_pct"] < 100)]
    joues, trouves = int(df["total_matches"].sum()), int(df["found_matches"].sum())
    mesures(
        mesure("Matchs trouvés", f"{nombre(trouves / joues * 100, 1)} %",
               f"{nombre(trouves)} sur {nombre(joues)}, comptés par joueur"),
        mesure("Joueurs jamais trouvés", nombre(len(jamais)), f"sur {nombre(len(df))} joueurs"),
        mesure("Trouvés en partie", nombre(len(partiels))),
        mesure("Toujours trouvés", nombre(len(df) - len(jamais) - len(partiels))),
    )
    g, dr = st.columns(2, gap="medium")
    with g, carte("jamais", "Jamais trouvés"):
        if jamais.empty:
            vide("Chaque joueur a au moins un match trouvé")
        else:
            t = jamais[["compet", "player", "total_matches"]].rename(columns={
                "compet": "Circuit", "player": "Joueur", "total_matches": "Matchs joués"})
            tableau(t.sort_values("Matchs joués", ascending=False), "t_jamais",
                    {"Matchs joués": "nombre"}, export="jamais_trouves.csv")
    with dr, carte("partiels", "Trouvés en partie"):
        if partiels.empty:
            vide("Aucun joueur trouvé à moitié")
        else:
            t = partiels[["compet", "player", "total_matches", "missing_matches",
                          "coverage_pct"]].rename(columns={
                "compet": "Circuit", "player": "Joueur", "total_matches": "Matchs",
                "missing_matches": "Manquants", "coverage_pct": "Trouvés"})
            tableau(t.sort_values(["Trouvés", "Matchs"], ascending=[True, False]), "t_partiels",
                    {"Matchs": "nombre", "Manquants": "nombre", "Trouvés": "part"},
                    export="trouves_en_partie.csv")
    note("Un joueur absent vient le plus souvent d'un nom écrit autrement sur OrbitX.")
