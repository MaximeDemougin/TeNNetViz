"""Le modele voit-il juste ? Ce qu'il annonce, contre ce qui arrive."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from affichage import nombre, pourcent
from apparence import graphiques as gr
from apparence.composants import carte, mesure, mesures, note, poser, vide
from apparence.tableaux import tableau
from calculs import (
    DIMENSIONS, MATCHS_MIN, etiquette, fiabilite, notes_du_modele, pour_le_modele,
)


def afficher(d) -> None:
    t = pour_le_modele(d)
    n = notes_du_modele(t)
    if n is None or n["paris"] < MATCHS_MIN:
        vide("Trop peu de paris pour juger le modèle",
             f"Il en faut au moins {MATCHS_MIN} avec une prédiction ; il y en a {len(t)}.")
        return
    ecart = n["observe"] - n["annonce"]
    face = {"mieux": "le modèle fait mieux", "moins bien": "le marché fait mieux",
            "egal": "à égalité, au hasard près"}[n["contre_marche"]]
    mesures(
        mesure("Annoncé gagnant", pourcent(n["annonce"]), "en moyenne, par le modèle"),
        mesure("Réellement gagné", pourcent(n["observe"]),
               f"{nombre(ecart, 1, True)} points, "
               + ("dans la marge du hasard" if n["annonce_juste"] else "au-delà du hasard"),
               "" if n["annonce_juste"] else "gain" if ecart > 0 else "perte"),
        mesure("Erreur du modèle", nombre(n["brier"], 4), "score de Brier, plus bas = mieux"),
        mesure("Erreur du marché", nombre(n["brier_marche"], 4),
               face),
    )
    gauche, droite = st.columns([3, 2], gap="medium")
    with gauche, carte("fiabilite", "Annoncé contre observé"):
        paliers = st.slider("Nombre de paliers", 4, 12, 8, key="pref_paliers")
        f = fiabilite(t, paliers)
        if f.empty:
            vide("Trop peu de paris pour faire des paliers")
        else:
            gr.tracer(gr.fiabilite(f), "g_fiabilite")
    with droite, carte("fiabilite_lire", "Comment lire ce graphique"):
        poser("<p class='tn-note'>Chaque point réunit les paris auxquels le modèle donnait à peu "
              "près la même chance. Sur la ligne en tirets, il voit juste. <b>En dessous, il est "
              "trop optimiste</b> : il annonce plus de victoires qu'il n'en arrive, et l'avantage "
              "affiché sur le site est surestimé d'autant.</p>")
        poser("<p class='tn-note'>La barre verticale est la fourchette : si elle touche la ligne, "
              "l'écart peut n'être que du hasard.</p>")
        poser("<p class='tn-note'>Ces paris ne sont pas un tirage au sort : ce sont ceux où le "
              "modèle voyait un avantage. Il est donc normal qu'il s'y trompe un peu plus "
              "souvent dans ce sens-là.</p>")
        poser(f"<p class='tn-note'>Log loss : modèle {nombre(n['logloss'], 4)}, marché "
              f"{nombre(n['logloss_marche'], 4)}. ECE : {nombre(n['ece'], 4)}.</p>")
    with carte("modele_table", "Par catégorie"):
        dims = [k for k in DIMENSIONS if k not in ("Tournoi", "Jour de la semaine")]
        st.session_state.setdefault("pref_modele_dim", "Circuit")
        dim = st.pills("Découper par", dims, key="pref_modele_dim",
                       label_visibility="collapsed") or "Circuit"
        lignes = []
        for nom, g in t.assign(c=etiquette(t, dim)).dropna(subset=["c"]).groupby("c"):
            if len(g) < MATCHS_MIN:
                continue
            m = notes_du_modele(g)
            lignes.append({dim: nom, "Paris": m["paris"], "Annoncé": m["annonce"],
                           "Observé": m["observe"], "Écart (points)": m["observe"] - m["annonce"],
                           "Brier": m["brier"], "Brier du marché": m["brier_marche"]})
        if not lignes:
            vide(f"Aucune catégorie n'a {MATCHS_MIN} paris")
            return
        tableau(pd.DataFrame(lignes).sort_values("Paris", ascending=False), f"t_modele_{dim}",
                {"Paris": "nombre", "Annoncé": "part", "Observé": "part"},
                colorer=("Écart (points)",),
                colonnes={"Écart (points)": st.column_config.NumberColumn(format="%+.1f"),
                          "Brier": st.column_config.NumberColumn(format="%.4f"),
                          "Brier du marché": st.column_config.NumberColumn(format="%.4f")})
        note(f"Les catégories de moins de {MATCHS_MIN} paris ne sont pas montrées.")
