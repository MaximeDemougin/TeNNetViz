"""Ce que toutes les pages lisent de la session : le compte, ses paris, la vue.

Les paris passent toujours par le cache de `data` : la page n'en garde plus
de copie a elle. L'ancienne copie de session ne vieillissait jamais -- un
onglet laisse ouvert montrait encore les gains de la veille.
"""

from __future__ import annotations

import logging

import pandas as pd
import streamlit as st

import data
from affichage import en_unites
from calculs import preparer
from utils import now_paris

logger = logging.getLogger(__name__)


def exiger_connexion() -> None:
    """A appeler en TETE de chaque page.

    Sur un serveur qui vient de demarrer, un lien direct vers une page
    l'execute SANS passer par `app.py`, donc sans ecran de connexion : sans ce
    garde, la page montrerait les paris a n'importe qui.
    """
    if st.session_state.get("logged_in", False):
        return
    if "logged_in" not in st.session_state:
        try:
            st.switch_page("app.py")
        except Exception:
            # Hors du site (un test, un import) il n'y a pas d'accueil ou
            # aller ; le garde ci-dessous suffit.
            pass
    st.info("Connecte-toi pour voir cette page.")
    st.stop()


def compte() -> int:
    return int(st.session_state["ID_USER"])


def _lire(finished: bool) -> pd.DataFrame:
    """Les paris, ou un message et l'arret de la page si la base ne repond pas.

    Jamais un tableau vide a la place : « aucun pari » et « base injoignable »
    ne doivent pas se ressembler.
    """
    try:
        return data.prepare_bets_data(compte(), finished=finished)
    except Exception:
        logger.exception("lecture des paris impossible")
        st.error("Base de données injoignable. Réessaie dans un instant.")
        st.stop()


def paris_regles() -> pd.DataFrame:
    """Les paris regles de la saison choisie, tels que `data` les prepare."""
    return _lire(finished=True)


def paris_prets() -> pd.DataFrame:
    """Les memes, tries et mis dans l'unite d'affichage."""
    return preparer(paris_regles(), en_unites())


def paris_en_cours() -> pd.DataFrame:
    """Les paris dont le match n'est pas regle, du plus proche au plus lointain."""
    p = _lire(finished=False)
    if p is None or p.empty:
        return pd.DataFrame()
    p = p.copy()
    p["Date"] = pd.to_datetime(p["Date"], errors="coerce")
    return p.sort_values("Date", kind="stable", na_position="last").reset_index(drop=True)


def saisons() -> list[str]:
    try:
        return data.saisons_disponibles(compte())
    except Exception:
        return []


def saison_choisie() -> str | None:
    return st.session_state.get("saison")


def nom_de_la_saison() -> str:
    s = saison_choisie()
    return "toutes les saisons" if s in (None, "Toutes") else f"saison {s}"


def actualiser() -> None:
    """Relit la base au prochain affichage."""
    st.cache_data.clear()
    for cle in ("bankroll_cached", "bankroll_cached_user_id"):
        st.session_state.pop(cle, None)


def maintenant() -> pd.Timestamp:
    return pd.Timestamp(now_paris())


def choisir_vue(vues: dict[str, str], cle: str) -> str:
    """Le selecteur de vue d'une page ; la vue vit dans l'adresse (`?vue=`).

    L'adresse fait foi quand elle nomme une vue connue : c'est ce qui permet
    d'ouvrir « Performance, vue Risque » d'un lien ou d'un marque-page. Sinon
    on retrouve la derniere vue ouverte sur cette page.
    """
    etat, premiere = f"pref_vue_{cle}", next(iter(vues))
    demandee = st.query_params.get("vue")
    if demandee in vues:
        st.session_state[etat] = demandee
    elif st.session_state.get(etat) not in vues:
        st.session_state[etat] = premiere

    def _noter():
        # Recliquer la vue ouverte la DEselectionne : on la garde.
        if st.session_state[etat] is None:
            st.session_state[etat] = st.query_params.get("vue") or premiere
        st.query_params["vue"] = st.session_state[etat]

    st.segmented_control("Vue", list(vues), format_func=vues.get, key=etat,
                         on_change=_noter, label_visibility="collapsed")
    choisie = st.session_state[etat] or premiere
    if demandee != choisie:
        st.query_params["vue"] = choisie
    return choisie
