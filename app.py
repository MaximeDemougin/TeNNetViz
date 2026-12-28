# ruff: noqa: E402
"""L'entree du site : la session, la barre du haut, les pages.

CINQ entrees, chacune repond a une question :

    Aujourd'hui   ou j'en suis, qu'est-ce qui est en jeu
    Paris         le detail des paris : en cours, a venir, passes
    Performance   est-ce que ca marche, ou, et avec quel risque
    Direct        les matchs qui se jouent, et ceux qui ont ete collectes
    Système       est-ce que la machine tourne

Le site en portait treize. Les vues d'une meme question sont maintenant dans
la meme page, avec les memes filtres ; les anciennes adresses y menent.
"""
import os
import re
import sys
import time

import streamlit as st


def _env_flag(name: str) -> bool:
    return os.getenv(name, "").strip().lower() in {"1", "true", "yes", "on"}


project_path = re.sub(
    r"TeNNetViz.*", "TeNNetViz/", os.path.dirname(os.path.abspath(__file__))
)
os.chdir(project_path)
st.session_state["project_path"] = project_path
if project_path not in sys.path:
    sys.path.append(project_path)

import demo
from affichage import CLE_PRESENTATION, CLE_UNITE, EUROS, UNITES, argent, presentation
from apparence.composants import e, poser, tete
from apparence.feuille import feuille
from apparence.jetons import jetons
from data import load_bankroll, prepare_bets_data
from session import actualiser, saisons
from vues import connexion

st.set_page_config(page_title="TeNNet", page_icon="static/marque.png", layout="wide",
                   initial_sidebar_state="collapsed")
st.html(feuille(jetons()["nom"]))
if not st.session_state.get("feuille_posee"):
    # Le navigateur charge le lecteur de feuille a la demande : a l'ouverture,
    # la page s'affichait nue 60 a 100 ms. On retient la suite, UNE fois par
    # session, le temps qu'il arrive. (`st.markdown` a ete essaye : 200 ms.)
    st.session_state["feuille_posee"] = True
    time.sleep(0.15)

st.session_state.setdefault("logged_in", False)
st.session_state.setdefault("ID_USER", None)
st.session_state.setdefault("username", "")
if not st.session_state.logged_in and (_env_flag("TENNETVIZ_DEV_AUTO_LOGIN") or demo.active()):
    st.session_state.logged_in = True
    st.session_state.ID_USER = int(os.getenv("TENNETVIZ_DEV_USER_ID", "1"))
    st.session_state.username = os.getenv("TENNETVIZ_DEV_USERNAME",
                                          "démo" if demo.active() else "dev")

# Streamlit oublie un reglage des que son bouton n'est plus a l'ecran. Le
# reposer a chaque passage le garde d'une page a l'autre.
for _cle in [c for c in st.session_state if str(c).startswith("pref_")]:
    st.session_state[_cle] = st.session_state[_cle]

# ── Les pages ─────────────────────────────────────────────────────────

aujourdhui = st.Page("ecrans/aujourdhui.py", title="Aujourd'hui", default=True)
paris = st.Page("ecrans/paris.py", title="Paris")
performance = st.Page("ecrans/performance.py", title="Performance")
live = st.Page("ecrans/live.py", title="Direct")
match = st.Page("ecrans/match.py", title="Matchs joués")
systeme = st.Page("ecrans/systeme.py", title="Système")

#: Ancienne adresse -> (page, vue). Un marque-page ne doit pas tomber sur une
#: page introuvable parce que le site a ete range.
ANCIENNES = {
    "dashboard": (performance, "courbe"),
    "bets_en_cours": (paris, "en-cours"),
    "future_matchs": (paris, "a-venir"),
    "calibration": (performance, "modele"),
    "bankroll": (performance, "risque"),
    "streaks": (performance, "risque"),
    "players": (performance, "joueurs"),
    "alerts": (systeme, "sante"),
    "ws_odds_monitor": (systeme, "cotes"),
    "orbitx_coverage": (systeme, "couverture"),
    "data_explorer": (systeme, "explorer"),
}


def _redirection(page, vue):
    def aller():
        # Dans la session ET dans l'adresse : l'adresse seule se perd parfois
        # pendant le changement de page.
        st.session_state[f"pref_vue_{page.url_path}"] = vue
        st.switch_page(page, query_params={"vue": vue})

    return aller


_pages = [aujourdhui, paris, performance, live, match, systeme] + [
    st.Page(_redirection(*cible), title=adresse, url_path=adresse)
    for adresse, cible in ANCIENNES.items()
]
page = st.navigation(_pages, position="hidden")


# ── La barre du haut ──────────────────────────────────────────────────


def _deconnecter():
    garder = {"project_path"}
    for cle in [c for c in st.session_state if c not in garder]:
        del st.session_state[cle]


def _choisir_la_saison():
    st.session_state["saison"] = st.session_state["choix_saison"]


def _regler_la_saison() -> None:
    """Une saison a la fois, la plus recente par defaut, sur toutes les pages."""
    options = [*saisons(), "Toutes"]
    if len(options) == 1:
        st.session_state["saison"] = None
        return
    if st.session_state.get("saison") not in options:
        st.session_state["saison"] = options[0]
    # Reposee a CHAQUE passage : juste apres un redemarrage du site, le menu
    # change d'identite entre deux passages et perdrait le premier choix.
    st.session_state["choix_saison"] = st.session_state["saison"]
    st.selectbox("Saison", options, key="choix_saison", on_change=_choisir_la_saison,
                 format_func=lambda s: "Toutes" if s == "Toutes" else f"Saison {s}",
                 label_visibility="collapsed")


def _bankroll():
    if st.session_state.get("bankroll_cached_user_id") != st.session_state.ID_USER:
        try:
            st.session_state["bankroll_cached"] = load_bankroll(st.session_state.ID_USER)
            st.session_state["bankroll_cached_user_id"] = st.session_state.ID_USER
        except Exception:
            st.session_state["bankroll_cached"] = None
    return st.session_state.get("bankroll_cached")


def _nombre_en_cours() -> int:
    try:
        return len(prepare_bets_data(st.session_state.ID_USER, finished=False))
    except Exception:
        return 0


def barre() -> None:
    n = _nombre_en_cours()
    liens = [(aujourdhui, "Aujourd'hui"), (paris, f"Paris ({n})" if n else "Paris"),
             (performance, "Performance"), (live, "Direct")]
    if not presentation():
        liens.append((systeme, "Système"))
    # « Matchs joués » est la seconde moitie du direct, pas une sixieme entree.
    ouverte = live.url_path if page.url_path == match.url_path else page.url_path
    with st.container(key="barre", horizontal=True, vertical_alignment="center"):
        poser("<div class='tn-marque'><img src='app/static/marque.png' alt=''>"
              "<span>TeNNet</span></div>")
        with st.container(key="barre_nav", horizontal=True, width="content", gap=None):
            for i, (cible, libelle) in enumerate(liens):
                actif = "nav_actif" if cible.url_path == ouverte else "nav"
                with st.container(key=f"{actif}_{i}", width="content"):
                    st.page_link(cible, label=libelle)
        with st.container(key="barre_reglages", horizontal=True, width="content"):
            if demo.active():
                poser("<div class='tn-etat'>Données fictives</div>")
            elif presentation():
                poser("<div class='tn-etat'>Présentation</div>")
            _regler_la_saison()
            with st.popover("Affichage", icon=":material/tune:"):
                st.session_state.setdefault(CLE_UNITE, EUROS)
                st.radio("Montants", [EUROS, UNITES], key=CLE_UNITE, horizontal=True,
                         disabled=presentation(),
                         help="Une unité = la mise du pari. Tous les paris pèsent alors "
                              "pareil, quelle que soit la mise.")
                st.toggle("Mode présentation", key=CLE_PRESENTATION,
                          help="Pour montrer le site : aucun montant en euros, ni compte, "
                               "ni bankroll, ni page technique.")
                st.caption("Thème clair ou sombre : menu ⋮ en haut à droite, puis Settings.")
            with st.popover("Compte" if presentation() else st.session_state.username or "Compte",
                            icon=":material/person:"):
                if not presentation():
                    poser(f"<p class='tn-note'>Bankroll {e(argent(_bankroll(), unites=False))}</p>")
                st.button("Actualiser les données", icon=":material/refresh:",
                          on_click=actualiser, width="stretch")
                st.button("Se déconnecter", icon=":material/logout:",
                          on_click=_deconnecter, width="stretch")


if not st.session_state.logged_in:
    # Les pages existent mais AUCUNE ne tourne : l'adresse demandee reste, et
    # c'est elle qui s'ouvre une fois connecte.
    connexion.afficher()
    st.stop()

barre()
if page.url_path in (live.url_path, match.url_path):
    tete("Direct")
    with st.container(key="sous_nav", horizontal=True, gap=None):
        for i, (cible, libelle) in enumerate(((live, "En cours"), (match, "Matchs joués"))):
            etat = "nav_actif" if cible.url_path == page.url_path else "nav"
            with st.container(key=f"{etat}_direct_{i}", width="content"):
                st.page_link(cible, label=libelle)
page.run()
