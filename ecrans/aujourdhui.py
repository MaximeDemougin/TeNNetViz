"""Aujourd'hui : ou j'en suis, ce qui est en jeu, ce qui demande un oeil.

La page d'accueil. Elle repond en un ecran, sans filtre et sans reglage ;
chaque bloc mene a la page qui en dit plus.
"""

import pandas as pd
import streamlit as st

import data
from affichage import (
    argent, circuit, cote, date_longue, en_unites, pluriel, pourcent, presentation, sens,
)
from apparence import graphiques as gr
from apparence.composants import (
    camps, carte, e, lien_flashscore, mesure, mesures, note, poser, signe, tete, vide,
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
with st.container(key="tete_accueil", horizontal=True, vertical_alignment="center"):
    tete(date_longue(m).capitalize())
    if len(d) and d["quand"].dt.normalize().nunique() >= film.JOURS_MIN:
        if st.button("Revivre la saison", type="primary", icon=":material/play_arrow:"):
            st.session_state["pref_vue_performance"] = "film"
            st.switch_page("ecrans/performance.py", query_params={"vue": "film"})


def _periode(libelle: str, p: pd.DataFrame) -> str:
    s = synthese(p)
    detail = pluriel(s["paris"], "pari") if s["paris"] else "aucun pari réglé"
    # Un ROI ne se lit pas sur trois paris : on ne l'ecrit qu'a partir de trente.
    if s["paris"] >= MATCHS_MIN:
        detail += f", ROI {pourcent(s['roi'], 1, True)}"
    return mesure(libelle, argent(s["gain"], signe=True) if s["paris"] else "—", detail,
                  sens(s["gain"]))


gauche, droite = st.columns([2, 1], gap="medium")
with gauche, carte("saison", pleine=True):
    if d.empty:
        vide(f"Aucun pari réglé : {nom_de_la_saison()}",
             "La courbe démarre au premier match terminé. Le menu « Saison », en haut à "
             "droite, ouvre les saisons passées.")
    else:
        s, jour = synthese(d), m.normalize()
        mesures(
            mesure(f"Gains, {nom_de_la_saison()}", argent(s["gain"], signe=True),
                   f"{pluriel(s['paris'], 'pari')}, " + (
                       f"ROI {pourcent(s['roi'], 1, True)} pour "
                       f"{pourcent(s['roi_attendu'], 1, True)} attendus"
                       if s["paris"] >= MATCHS_MIN else "trop tôt pour lire un ROI"),
                   sens(s["gain"]), heros=True),
            _periode("Aujourd'hui", depuis(d, jour)),
            _periode("7 jours", depuis(d, jour - pd.Timedelta(days=6))),
            _periode("30 jours", depuis(d, jour - pd.Timedelta(days=29))), nue=True)
        # Un point par journee des qu'il y en a assez : la saison entiere tient
        # alors en 300 points au lieu de dix mille, telephone compris.
        axe = "jour" if d["quand"].dt.normalize().nunique() > 45 else "date"
        gr.tracer(gr.courbe(d, axe, hauteur=350), "g_accueil")


@st.fragment(run_every=CADENCE)
def _en_jeu() -> None:
    p = paris_en_cours()
    if p.empty:
        poser("<div class='tn-titre'><b>En jeu</b></div>")
        vide("Rien en jeu", "Aucun pari en attente de résultat.")
        return
    engage = float(len(p)) if u else p["Mise"].sum()
    # Le point qui bat ne s'allume que si un match a VRAIMENT commence.
    vivant = "<i class='tn-vivant'></i>" if (p["Date"] <= maintenant()).any() else ""
    poser(f"<div class='tn-titre'><b>{vivant}En jeu</b><span>{pluriel(len(p), 'pari')}, "
          f"{argent(engage)} engagés</span></div>")
    with st.container(height=392, border=False, key="defile_en_jeu"):
        poser(liste(p, maintenant(), u))


with droite, carte("en_jeu", pleine=True):
    _en_jeu()

# Deux colonnes dont la premiere se redivise : le bord de la derniere tombe
# exactement sous celui du panneau « En jeu », ce que trois tiers ne font pas.
c12, c3 = st.columns([2, 1], gap="medium")
c1, c2 = c12.columns(2, gap="medium")
with c1, carte("resultats", "Derniers résultats", pleine=True):
    if d.empty:
        vide("Pas encore de résultat")
    else:
        lignes = []
        for r in d.iloc[::-1].head(7).to_dict("records"):
            joueur, adverse = camps(r["Match"], r["player_bet"])
            lignes.append(
                f"<a href='{lien_flashscore(e(r['ID_MATCH']))}' target='_blank' rel='noopener'>"
                f"<span class='deux'><b>{e(joueur)} <em>contre {e(adverse)}</em></b>"
                f"<i>{e(quand(r['quand'], m).replace('depuis ', ''))}, {e(r['Score'])}</i></span>"
                f"<span class='chiffre'>{signe(r['gain'], argent(r['gain'], signe=True))}"
                f"<i>à {cote(r['Cote'])}</i></span></a>")
        poser(f"<div class='tn-liste tn-resultats'>{''.join(lignes)}</div>")

try:
    futurs = a_venir.preparer(data.load_future_matchs())
except Exception:
    futurs = pd.DataFrame()
with c2, carte("occasions", "Meilleures occasions à venir", pleine=True):
    o = a_venir.occasions(futurs, 7) if len(futurs) else pd.DataFrame()
    if o.empty:
        vide("Aucune occasion en ce moment",
             "Aucun prix ne dépasse assez la cote juste du modèle.")
    else:
        poser("<div class='tn-liste tn-resultats'>" + "".join(
            f"<a href='{lien_flashscore(e(r['ID_MATCH']))}' target='_blank' rel='noopener'>"
            f"<span class='deux'><b>{e(r['nom'])} <em>contre {e(r['adverse'])}</em></b>"
            f"<i>{e(quand(r['Date'], m))}, {e(circuit(r['Compétition']))}</i></span>"
            f"<span class='chiffre'>{signe(r['avantage'], pourcent(r['avantage'], 1, True))}"
            f"<i>{cote(r['prix'])} pour {cote(r['juste'])}</i></span></a>"
            for r in o.to_dict("records")) + "</div>")

with c3:
    if presentation():
        # Devant quelqu'un, l'etat des machines n'interesse personne.
        with carte("surfaces", "Par surface"):
            if d.empty:
                vide("Pas encore de résultat")
            else:
                gr.tracer(gr.fourchettes(segments(d, "Surface"), 300), "g_surfaces")
                note("La barre couvre neuf cas sur dix, le trait marque l'attendu.")
    else:
        try:
            sans_marche = len(data.load_future_matchs_missing_betfair(60))
        except Exception:
            sans_marche = None
        proches = int((futurs["Date"] <= m + pd.Timedelta(hours=3)).sum()) if len(futurs) else 0
        liste_points = points(preparer(paris_regles()), paris_en_cours(), m,
                              st.session_state.get("bankroll_cached"), sans_marche,
                              data.load_odds_latest_maj_time(), proches)
        ouverts = [p for p in liste_points if p.niveau != OK]
        with carte("points", "À vérifier",
                   "rien d'urgent" if not ouverts else pluriel(len(ouverts), "point")):
            poser("<div class='tn-liste tn-points'>" + "".join(
                f"<div><u class='{p.niveau}'></u><span><b>{e(p.titre)}</b>"
                f"<p>{e(p.detail)}</p></span></div>" for p in (ouverts or liste_points)[:6])
                + "</div>")
