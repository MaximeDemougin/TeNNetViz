"""Le modele voit-il juste ? Ce qu'il annonce, contre ce qui arrive."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from affichage import nombre, pourcent
from apparence import graphiques as gr
from apparence.composants import carte, mesure, mesures, note, vide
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
    mesures(
        mesure("Annoncé gagnant", pourcent(n["annonce"])),
        mesure("Réellement gagné", pourcent(n["observe"]),
               "dans la marge du hasard" if n["annonce_juste"] else "au-delà du hasard",
               "" if n["annonce_juste"] else "gain" if ecart > 0 else "perte"),
        mesure("Face au marché", {"mieux": "Devant", "moins bien": "Derrière",
                                  "egal": "À égalité"}[n["contre_marche"]], "",
               {"mieux": "gain", "moins bien": "perte", "egal": ""}[n["contre_marche"]],
               aide=f"Score de Brier : modèle {nombre(n['brier'], 4)}, marché "
                    f"{nombre(n['brier_marche'], 4)}. Log loss : {nombre(n['logloss'], 4)} et "
                    f"{nombre(n['logloss_marche'], 4)}. ECE : {nombre(n['ece'], 4)}. "
                    "Plus bas = mieux."),
    )
    with carte("fiabilite", "Annoncé contre observé"):
        paliers = st.slider("Nombre de paliers", 4, 12, 8, key="pref_paliers", width=320)
        f = fiabilite(t, paliers)
        if f.empty:
            vide("Trop peu de paris pour faire des paliers")
        else:
            gr.tracer(gr.fiabilite(f), "g_fiabilite")
        note("On ne parie que si le modèle voit un avantage : un léger optimisme est normal.")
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
