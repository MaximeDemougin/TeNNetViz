"""La courbe des gains, contre ce qui etait attendu."""

from __future__ import annotations

import numpy as np
import streamlit as st

from affichage import argent, date_courte, nombre, pluriel, pourcent, sens
from apparence import graphiques as gr
from apparence.composants import carte, e, mesure, mesures, poser, signe
from calculs import MATCHS_MIN, lecture_du_hasard, par_semaine, synthese
from vues import fiche

AXES = {"Par date": "date", "Par jour": "jour", "Par pari": "pari"}


def resume(d) -> None:
    s = synthese(d)
    ecart = s["gain"] - s["attendu"]
    tot = s["paris"] < MATCHS_MIN
    mesures(
        mesure("Gains nets", argent(s["gain"], signe=True),
               f"{signe(ecart, argent(ecart, signe=True))} par rapport à l'attendu",
               sens(s["gain"])),
        # Trois paris gagnes font « +151 % » : le chiffre reste, sans la couleur
        # d'un resultat.
        mesure("ROI", pourcent(s["roi"], 1, True),
               f"trop tôt pour conclure ({pluriel(s['paris'], 'pari')})" if tot
               else f"attendu {pourcent(s['roi_attendu'], 1, True)}",
               "" if tot else sens(s["roi"]), aide="Gains nets divisés par les mises."),
        mesure("Paris", nombre(s["paris"]),
               f"{pluriel(s['gagnes'], 'gagné')}, soit {pourcent(s['taux'], 0)}"),
        mesure("Mises", argent(s["mise"]),
               f"{argent(s['mise'] / max(s['paris'], 1), 1)} par pari en moyenne"),
    )


def lecture(d) -> None:
    h = lecture_du_hasard(d)
    if h is None:
        poser("<div class='tn-lecture'>Moins de 30 matchs : trop tôt pour séparer "
              "le résultat de la chance.</div>")
        return
    mot = "au-dessus" if h["ecart"] >= 0 else "en dessous"
    poser(f"<div class='tn-lecture {h['etat']}'><b>{e(argent(abs(h['ecart'])))} {mot} de "
          f"l'attendu.</b> {e(h['phrase'])}</div>")


def afficher(d) -> None:
    resume(d)
    with carte("courbe"):
        with st.container(horizontal=True, vertical_alignment="center"):
            st.session_state.setdefault("pref_axe", "Par date")
            axe = st.segmented_control("Axe", list(AXES), key="pref_axe",
                                       label_visibility="collapsed")
            st.session_state.setdefault("pref_attendu", True)
            attendu = st.toggle("Attendu", key="pref_attendu")
            hasard = st.toggle("Part du hasard", key="pref_hasard",
                               help="La zone où le résultat tombe neuf fois sur dix si le "
                                    "modèle voit juste.")
            reperes = st.toggle("Plus haut, plus bas", key="pref_reperes")
        axe = AXES.get(axe, "date")
        etat = gr.tracer(gr.courbe(d, axe, attendu, hasard, reperes), "g_courbe", selection=True)
        lecture(d)
    points = [p for p in etat["selection"]["points"] if p.get("customdata")]
    i = points[-1]["point_index"] if points else None
    if i is not None and axe == "jour":
        # Le point est une JOURNEE : on ouvre son dernier match.
        jour = d["quand"].dt.normalize()
        fins = np.flatnonzero((jour != jour.shift(-1)).to_numpy())
        i = int(fins[i]) if i < len(fins) else None
    connu = i is not None and i < len(d)
    s = par_semaine(d)
    if len(s) > 1:
        with carte("semaines", "Semaine par semaine", "le trait gris marque l'attendu"):
            textes = [f"semaine du {date_courte(r.semaine)}<br><b>{argent(r.gain, signe=True)}</b>"
                      f"<br>attendu {argent(r.attendu, signe=True)}<br>{nombre(r.paris)} paris"
                      for r in s.itertuples()]
            fig = gr.barres_signees(s["semaine"], s["gain"], textes, attendu=s["attendu"])
            fig.data[1].marker.size = max(2, min(16, int((190 if gr._etroit() else 700) / len(s))))
            gr._axe_des_mois(fig, s["semaine"].iloc[0], s["semaine"].iloc[-1])
            gr.tracer(fig, "g_semaines")
    # Tout en bas : l'ouverture relance la page, le reste doit etre dessine.
    fiche.au_choix(d.iloc[i] if connu else None, "courbe", (axe, i))
