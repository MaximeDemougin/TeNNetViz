"""Les paris dont le match n'est pas fini."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from affichage import argent, circuit, cote, en_unites, nombre, pourcent, tour
from apparence.composants import (
    camps, carte, e, fiche_pari, lien_flashscore, mesure, mesures, poser, signe, vide,
)
from apparence.tableaux import tableau
from config import CADENCE
from regles import quand
from session import maintenant, paris_en_cours
from vues import fiche

AFFICHAGES = ["Cartes", "Liste", "Tableau"]
_ORDRE = ["Commencés", "Aujourd'hui", "Demain", "Plus tard", "Heure inconnue"]


def moment(date, m) -> str:
    """Dans quel paquet range-t-on ce match ?

    « Commencés » se lit sur l'heure PREVUE : un match qui a pris du retard y
    figure aussi. Le direct, lui, sait -- d'ou le lien en tete de page.
    """
    t = pd.to_datetime(date, errors="coerce")
    if pd.isna(t):
        return "Heure inconnue"
    if t <= m:
        return "Commencés"
    jours = (t.normalize() - m.normalize()).days
    return "Aujourd'hui" if jours == 0 else "Demain" if jours == 1 else "Plus tard"


def liste(p: pd.DataFrame, m, unites: bool, groupes: bool = True, courte: bool = False) -> str:
    """Une ligne par pari, l'heure a gauche, l'argent a droite. `courte` : la
    version de l'accueil -- qui, contre qui, a quelle cote, combien."""
    lignes, dernier = [], None
    for r in p.to_dict("records"):
        g = moment(r["Date"], m)
        if groupes and g != dernier:
            lignes.append(f"<div class='groupe'>{e(g)}</div>")
            dernier = g
        joueur, adverse = camps(r["Match"], r["player_bet"])
        t = pd.to_datetime(r["Date"], errors="coerce")
        heure = "—" if pd.isna(t) else t.strftime("%H:%M")
        av = (r["Cote"] / r["Prédiction"] - 1) * 100 if r["Prédiction"] else None
        mise = argent(1 if unites else r["Mise"], unites=unites)
        possible = argent((1 if unites else r["Mise"]) * (r["Cote"] - 1), signe=True, unites=unites)
        debut = (f"<a href='{lien_flashscore(e(r['ID_MATCH']))}' target='_blank' rel='noopener'>"
                 f"<span class='heure'>{heure}</span>")
        if courte:
            lignes.append(
                f"{debut}<span class='deux'><b>{e(joueur)}</b><i>{e(adverse)}</i></span>"
                f"<span class='fort'>{cote(r['Cote'])}</span>"
                f"<span class='chiffre'>{mise}</span></a>")
            continue
        lignes.append(
            f"{debut}<span class='deux'><b>{e(joueur)} <em>contre {e(adverse)}</em></b>"
            f"<i>{e(circuit(r['Compétition']))}, {e(r.get('Tournoi'))}</i></span>"
            f"<span class='chiffre'>{cote(r['Cote'])}<i>{signe(av, pourcent(av, 1, True))}</i></span>"
            f"<span class='chiffre'>{mise}<i>{possible}</i></span></a>")
    return f"<div class='tn-liste tn-paris'>{''.join(lignes)}</div>"


@st.fragment(run_every=CADENCE)
def afficher() -> None:
    p, m, u = paris_en_cours(), maintenant(), en_unites()
    if p.empty:
        vide("Aucun pari en cours")
        return
    base = p["Mise"] if not u else pd.Series(1.0, index=p.index)
    possible, attendu = base * (p["Cote"] - 1), base * (p["Cote"] / p["Prédiction"] - 1)
    mesures(
        mesure("Paris", nombre(len(p))),
        mesure("Engagé", argent(base.sum())),
        mesure("Si tout gagne", argent(possible.sum(), signe=True)),
        mesure("Attendu", argent(attendu.sum(), signe=True)),
    )
    with st.container(horizontal=True, vertical_alignment="center"):
        st.session_state.setdefault("pref_en_cours", "Cartes")
        mode = st.segmented_control("Affichage", AFFICHAGES, key="pref_en_cours",
                                    label_visibility="collapsed") or "Cartes"
        presents = [c for c in ("Atp", "Wta", "Doubles") if c in set(p["Compétition"])]
        choix = st.pills("Circuit", presents, selection_mode="multi", key="pref_en_cours_circuit",
                         format_func=circuit, label_visibility="collapsed") if len(presents) > 1 else []
        # La zone s'actualise seule : elle dit de quand date ce qu'on lit.
        poser(f"<span class='tn-note'>actualisé à {m:%H:%M:%S}</span>")
    if choix:
        p = p[p["Compétition"].isin(choix)].reset_index(drop=True)
    if mode == "Liste":
        with carte("liste_en_cours"):
            poser(liste(p, m, u))
        return
    if mode == "Tableau":
        t = pd.DataFrame({
            "Date": p["Date"], "Pari sur": p["player_bet"], "Match": p["Match"],
            "Circuit": p["Compétition"].map(circuit), "Tournoi": p["Tournoi"],
            "Tour": p["Round"].map(tour), "Surface": p["Surface"],
            "Mise": 1.0 if u else p["Mise"], "Cote": p["Cote"], "Cote juste": p["Prédiction"],
            "Avantage": (p["Cote"] / p["Prédiction"] - 1) * 100,
            "Gain possible": (1.0 if u else p["Mise"]) * (p["Cote"] - 1)})
        i = tableau(t, "t_en_cours", {
            "Mise": "mise2" if not u else "mise", "Cote": "cote", "Cote juste": "cote",
            "Avantage": "pourcent", "Gain possible": "argent2" if not u else "argent"},
            colorer=("Avantage",), selection=True, export="paris_en_cours.csv",
            colonnes={"Date": st.column_config.DatetimeColumn(format="DD/MM HH:mm")})
        fiche.au_choix(None if i is None else p.iloc[i], "en_cours", i)
        return
    p["_g"] = [moment(x, m) for x in p["Date"]]
    for g in _ORDRE:
        lot = p[p["_g"] == g]
        if lot.empty:
            continue
        st.markdown(f"#### {g}")
        colonnes = st.columns(3, gap="small")
        for k, (i, r) in enumerate(lot.iterrows()):
            with colonnes[k % 3], st.container(key=f"carte_pari_{i}", gap="small"):
                poser(fiche_pari(r, quand(r["Date"], m), u))
                if st.button("Détail", key=f"ouvrir_{r['ID_MATCH']}_{i}", type="tertiary"):
                    fiche.demander(r)
