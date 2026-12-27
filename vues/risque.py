"""Le risque : les baisses traversees, les suites, et ce qui peut venir."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from affichage import (
    argent, date_courte, nombre, pluriel, presentation,
)
from apparence import graphiques as gr
from apparence.composants import carte, mesure, mesures, note, vide
from apparence.tableaux import tableau
from calculs import creux, projection, suites


def afficher(d) -> None:
    c, t = creux(d), suites(d)
    gagnees, perdues = t[t["gagnee"]], t[~t["gagnee"]]

    def _pire(s):
        if s.empty:
            return "0", ""
        r = s.loc[s["longueur"].idxmax()]
        return nombre(r["longueur"]), f"du {date_courte(r['debut'])} au {date_courte(r['fin'])}"

    if c["retour"] is not None:
        fin = f"effacée le {date_courte(c['retour'])}"
    elif c["fond"] is not None:
        fin = "pas encore effacée"
    else:
        fin = ""
    en_cours = t.iloc[-1]
    n_perdues, quand_perdues = _pire(perdues)
    n_gagnees, quand_gagnees = _pire(gagnees)
    mesures(
        mesure("Pire baisse", argent(c["pire"], signe=True),
               f"du {date_courte(c['debut'])} au {date_courte(c['fond'])}, {fin}"
               if c["fond"] is not None else "aucune", "perte" if c["pire"] < 0 else ""),
        mesure("Baisse en cours", argent(c["actuel"], signe=True),
               "au sommet" if c["actuel"] >= 0 else "sous le dernier sommet"),
        mesure("Plus longue suite perdue", n_perdues, quand_perdues),
        mesure("Plus longue suite gagnée", n_gagnees, quand_gagnees),
        mesure("En ce moment", pluriel(int(en_cours["longueur"]), "pari"),
               "gagnés d'affilée" if en_cours["gagnee"] else "perdus d'affilée"),
    )
    gauche, droite = st.columns([3, 2], gap="medium")
    with gauche, carte("baisses", "Distance au dernier sommet", pleine=True):
        gr.tracer(gr.baisses(d, c["serie"]), "g_baisses")
    with droite, carte("suites", "Longueur des suites", pleine=True):
        gr.tracer(gr.suites(t), "g_suites")
    with carte("projection", "Et la suite ?"):
        _projection(d)


def _projection(d) -> None:
    note("On rejoue au hasard les paris affichés pour dessiner des saisons possibles. C'est "
         "l'avenir tel que le passé : si l'avantage disparaît, cette projection ne le sait pas.")
    montre = presentation()
    # En presentation, tout part de 100 : on montre une forme, pas une somme.
    capital = 100.0 if montre else float(st.session_state.get("bankroll_cached") or 1000)
    suffixe = " %" if montre else " €"
    c1, c2, c3, c4 = st.columns(4)
    st.session_state.setdefault("pref_mc_mode", "% fixe")
    with c1:
        if not montre:
            capital = float(st.number_input("Bankroll de départ (€)", 1, value=int(capital), step=50))
        mode = st.selectbox("Mise", ["% fixe", "% variable", "Kelly"], key="pref_mc_mode")
    with c2:
        if mode == "% fixe":
            reglage = st.slider("Part de la bankroll", 0.1, 10.0, 0.4, 0.1, format="%.1f %%")
        elif mode == "% variable":
            reglage = st.slider("Entre", 0.1, 10.0, (0.3, 0.8), 0.1, format="%.1f %%")
        else:
            reglage = (st.slider("Fraction de Kelly", 0.05, 1.0, 0.25, 0.05),
                       st.slider("Plafond par pari", 0.1, 10.0, 1.0, 0.1, format="%.1f %%"))
    with c3:
        horizon = st.slider("Paris à venir", 50, 2000, 500, 50)
        perte = st.slider("Perte qui arrête tout", 10, 100, 50, 5, format="%d %%")
    with c4:
        plancher = plafond = 0.0
        if not montre:
            plancher = st.number_input("Mise minimale (€)", 0.0, value=7.0, step=1.0)
            plafond = st.number_input("Mise maximale (€)", 0.0, value=500.0, step=10.0,
                                      help="0 : pas de maximum")
    noms = {"% fixe": "fixe", "% variable": "variable", "Kelly": "kelly"}
    libelle = {"% fixe": lambda r: f"{nombre(r, 1)} % fixe",
               "% variable": lambda r: f"de {nombre(r[0], 1)} à {nombre(r[1], 1)} %",
               "Kelly": lambda r: f"Kelly × {nombre(r[0], 2)}"}[mode](reglage)
    r = projection(d, capital, noms[mode], reglage, 1000, horizon, plancher, plafond, perte)
    if not r:
        vide("Pas assez de paris pour projeter")
        return
    r = {k: v for k, v in r.items() if k != "trajets"} | {"nom": libelle, "suffixe": suffixe}
    if any(s["suffixe"] != suffixe for s in st.session_state.get("scenarios", [])):
        st.session_state["scenarios"] = []
    gardes = st.session_state.setdefault("scenarios", [])
    tous = [r, *[s for s in gardes if s["nom"] != libelle][:2]]
    gr.tracer(gr.projections(tous, capital), "g_projection")
    with st.container(horizontal=True):
        if st.button("Garder pour comparer", icon=":material/add:",
                     help="Trois scénarios à la fois."):
            st.session_state["scenarios"] = [r, *[s for s in gardes if s["nom"] != libelle]][:3]
            st.rerun()
        if gardes and st.button("Vider la comparaison", type="tertiary"):
            st.session_state["scenarios"] = []
            st.rerun()
    def _somme(v):
        return f"{nombre(v)}{suffixe}"

    t = pd.DataFrame([{
        "Scénario": s["nom"], "Une fois sur deux, au moins": _somme(s["p50"][-1]),
        "Neuf fois sur dix, entre": f"{_somme(s['p5'][-1])} et {_somme(s['p95'][-1])}",
        "Fini en perte": s["en_perte"], "Arrêt atteint": s["ruine"],
        "Baisse traversée": s["baisse_mediane"]} for s in tous])
    tableau(t, "t_scenarios", {"Fini en perte": "part", "Arrêt atteint": "part",
                               "Baisse traversée": "part"})
