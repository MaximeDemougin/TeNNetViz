"""La saison dans le calendrier : jour par jour, mois par mois, et contre les
saisons precedentes."""

from __future__ import annotations

import pandas as pd
import streamlit as st

import data
from affichage import argent, en_unites, nom_du_mois, pluriel
from apparence import graphiques as gr
from apparence.composants import carte, note
from apparence.tableaux import tableau
from calculs import jour_de_saison, par_jour, par_mois, preparer
from session import compte, saison_choisie, saisons

MESURES = {"Gains": "gain", "ROI": "roi", "Nombre de paris": "paris"}


def par_annee(jours: pd.DataFrame, saison) -> list[tuple[int, pd.DataFrame]]:
    """Les grilles a dessiner : (annee, jours), la plus recente d'abord.

    Une saison choisie donne UNE grille, la sienne -- meme le 31 decembre,
    quand tous ses paris sont encore dates de l'annee d'avant.
    """
    if str(saison or "").isdigit():
        return [(int(saison), jours)]
    annee = jours["jour"].dt.year
    return [(int(a), jours[annee == a]) for a in sorted(annee.unique(), reverse=True)]


def afficher(d) -> None:
    with carte("calendrier", "Un carré par jour"):
        st.session_state.setdefault("pref_cal_mesure", "Gains")
        choix = st.segmented_control("Mesure", list(MESURES), key="pref_cal_mesure",
                                     label_visibility="collapsed")
        jours = par_jour(d)
        for annee, du in par_annee(jours, saison_choisie()):
            if saison_choisie() in (None, "Toutes"):
                st.markdown(f"#### {annee}")
            gr.tracer(gr.calendrier(du, int(annee), MESURES.get(choix, "gain")), f"g_cal_{annee}")
    m = par_mois(d).iloc[::-1]
    if len(m):
        plusieurs = m["mois"].dt.year.nunique() > 1
        with carte("mois", "Mois par mois"):
            t = pd.DataFrame({
                "Mois": [nom_du_mois(x.month) + (f" {x.year}" if plusieurs else "") for x in m["mois"]],
                "Paris": m["paris"], "Mises": m["mise"], "Gains": m["gain"],
                "Attendu": m["attendu"], "ROI": m["roi"], "Gagnés": m["taux"]})
            tableau(t, "t_mois", {"Paris": "nombre", "Mises": "mise", "Gains": "argent",
                                  "Attendu": "argent", "ROI": "pourcent", "Gagnés": "part"},
                    colorer=("Gains", "ROI"), export="mois.csv")


def comparer_les_saisons() -> None:
    """Les saisons superposees. Sans les filtres : la question est « suis-je en
    avance sur l'an dernier », pas « sur l'an dernier au gazon »."""
    noms = saisons()[:3]
    if len(noms) < 2:
        return
    series = {n: preparer(data._prepare_bets_data_cached(compte(), True, n), en_unites()) for n in noms}
    series = {n: s for n, s in series.items() if len(s)}
    if len(series) < 2:
        return
    recente, precedente = list(series)[:2]
    with carte("saisons", "Les saisons l'une sur l'autre", "chacune part du 1er janvier"):
        gr.tracer(gr.saisons(series), "g_saisons")
        a, b = series[recente], series[precedente]
        jour = float(jour_de_saison(a["quand"], recente).iloc[-1])
        meme = b[jour_de_saison(b["quand"], precedente) <= jour]
        avant = (f"la saison {precedente} en était à {argent(meme['gain'].sum(), signe=True)} "
                 f"en {pluriel(len(meme), 'pari')}" if len(meme)
                 else f"la saison {precedente} n'avait encore aucun pari réglé")
        note(f"À la même date, {avant} ; la saison {recente} en est à "
             f"{argent(a['gain'].sum(), signe=True)} en {pluriel(len(a), 'pari')}.")
