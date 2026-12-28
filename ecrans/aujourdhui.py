"""Aujourd'hui : ou j'en suis, ce qui est en jeu, ce qui demande un oeil.

La page d'accueil. La saison occupe la moitie de l'ecran, peinte sur ses
surfaces ; dessous, trois listes. Un souci ne prend une ligne que s'il existe.
"""

import pandas as pd
import streamlit as st

import data
from affichage import (
    argent, cote, date_longue, en_unites, pluriel, pourcent, presentation, sens,
)
from apparence import graphiques as gr
from apparence.composants import (
    affiche, avantage, carte, e, forme, lien_flashscore, poser, tableau_de_score,
    tete, vide,
)
from calculs import MATCHS_MIN, depuis, preparer, segments, synthese
from config import CADENCE
from regles import OK, points, quand
from session import (
    exiger_connexion, maintenant, nom_de_la_saison, paris_en_cours, paris_prets, paris_regles,
)
from vues import a_venir, film
from vues.en_cours import liste

exiger_connexion()

m, u = maintenant(), en_unites()
d = paris_prets()
with st.container(key="tete_accueil", horizontal=True, vertical_alignment="center",
                  horizontal_alignment="distribute"):
    tete(date_longue(m).capitalize())
    if len(d) and d["quand"].dt.normalize().nunique() >= film.JOURS_MIN:
        if st.button("Revivre la saison", type="primary"):
            st.session_state["pref_vue_performance"] = "film"
            st.switch_page("ecrans/performance.py", query_params={"vue": "film"})

try:
    futurs = a_venir.preparer(data.load_future_matchs())
except Exception:
    futurs = pd.DataFrame()

if not presentation():
    # Devant quelqu'un, l'etat des machines n'interesse personne.
    try:
        sans_marche = len(data.load_future_matchs_missing_betfair(60))
    except Exception:
        sans_marche = None
    proches = int((futurs["Date"] <= m + pd.Timedelta(hours=3)).sum()) if len(futurs) else 0
    for p in points(preparer(paris_regles()), paris_en_cours(), m,
                    st.session_state.get("bankroll_cached"), sans_marche,
                    data.load_odds_latest_maj_time(), proches):
        if p.niveau != OK:
            poser(f"<div class='tn-alerte {p.niveau}' title='{e(p.detail)}'>{e(p.titre)}</div>")


def _periode(libelle: str, p: pd.DataFrame) -> tuple[str, str]:
    return libelle, argent(p["gain"].sum(), signe=True) if len(p) else "—"


etroit = gr._etroit()
with st.container(key="terrain"):
    if d.empty:
        poser("<div class='tn-terrain-vide'></div>")
        affiche(argent(0), f"Aucun pari réglé : {nom_de_la_saison()}")
    else:
        s, jour = synthese(d), m.normalize()
        # Un ROI ne se lit pas sur trois paris : on ne l'ecrit qu'a partir de trente.
        affiche(argent(s["gain"], signe=True),
                f"{nom_de_la_saison().capitalize()}, {pluriel(s['paris'], 'pari')}"
                + (f", ROI {pourcent(s['roi'], 1, True)}" if s["paris"] >= MATCHS_MIN else ""),
                _periode("Aujourd'hui", depuis(d, jour)),
                _periode("7 jours", depuis(d, jour - pd.Timedelta(days=6))),
                _periode("30 jours", depuis(d, jour - pd.Timedelta(days=29))))
        # Un point par journee des qu'il y en a assez : la saison entiere tient
        # alors en 300 points au lieu de dix mille, telephone compris.
        axe = "jour" if d["quand"].dt.normalize().nunique() > 45 else "date"
        gr.tracer(gr.courbe(d, axe, hauteur=540 if etroit else 570, ciel=1.05 if etroit else .66,
                            total=False),
                  "g_accueil")


@st.fragment(run_every=CADENCE)
def _en_jeu() -> None:
    p = paris_en_cours()
    if p.empty:
        poser("<div class='tn-titre'><b>En jeu</b></div>")
        vide("Rien en jeu")
        return
    engage = float(len(p)) if u else p["Mise"].sum()
    poser(f"<div class='tn-titre'><b>En jeu</b><span>{pluriel(len(p), 'pari')}, "
          f"{argent(engage)}</span></div>")
    with st.container(height=436, border=False, key="defile_en_jeu"):
        poser(liste(p, maintenant(), u, courte=True))


c1, c2, c3 = st.columns(3, gap="large")
with c1, carte("en_jeu"):
    _en_jeu()

with c2, carte("resultats", "Derniers résultats"):
    if d.empty:
        vide("Pas encore de résultat")
    else:
        poser(forme(d))
        poser("<div class='tn-liste tn-resultats'>" + "".join(
            f"<a href='{lien_flashscore(e(r['ID_MATCH']))}' target='_blank' rel='noopener'>"
            f"{tableau_de_score(r['Match'], r['Score'], r['player_bet'])}"
            f"<span class='fort {sens(r['gain'])}'>{argent(r['gain'], signe=True)}</span></a>"
            for r in d.iloc[::-1].head(5).to_dict("records")) + "</div>")

with c3, carte("occasions", "Occasions à venir"):
    o = a_venir.occasions(futurs, 7) if len(futurs) else pd.DataFrame()
    if o.empty:
        vide("Aucune occasion en ce moment")
    else:
        poser("<div class='tn-liste tn-occasions'>" + "".join(
            f"<a href='{lien_flashscore(e(r['ID_MATCH']))}' target='_blank' rel='noopener'>"
            f"<span class='deux'><b>{e(r['nom'])} <em>contre {e(r['adverse'])}</em></b>"
            f"<i>{e(quand(r['Date'], m))}, à {cote(r['prix'])}</i></span>"
            f"{avantage(r['avantage'])}</a>"
            for r in o.to_dict("records")) + "</div>")

if presentation() and len(d):
    with carte("surfaces", "Par surface"):
        gr.tracer(gr.fourchettes(segments(d, "Surface"), 260), "g_surfaces")
