"""LES filtres, une seule fois, pour toutes les vues qui lisent les paris passes.

Une rangee au-dessus de la page : la periode d'abord, le reste derriere un
bouton. Un filtre vide ne filtre rien -- pas de liste ou tout est coche
d'avance, dont il fallait decocher neuf lignes pour en garder une.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from affichage import circuit, cote, nombre, pluriel, pourcent
from apparence.composants import poser
from calculs import avantage, etiquette
from session import maintenant

PERIODES = {"Toute la saison": None, "90 jours": 90, "30 jours": 30, "7 jours": 7,
            "Dates…": "dates"}
_LISTES = {"Circuit": "circuits", "Surface": "surfaces", "Niveau": "niveaux", "Tour": "tours"}
_CLES = ["pref_f_periode", "pref_f_dates", "pref_f_cote_min", "pref_f_cote_max",
         "pref_f_av_min", "pref_f_av_max", "pref_f_ratio",
         *(f"pref_f_{v}" for v in _LISTES.values())]


def _effacer() -> None:
    for cle in _CLES:
        st.session_state.pop(cle, None)


def appliquer(d: pd.DataFrame, maintenant_, periode=None, dates=None, listes=None,
              cote_min=None, cote_max=None, av_min=None, av_max=None,
              ratio=None) -> tuple[pd.DataFrame, list[str]]:
    """Le tableau reduit, et les filtres poses, en mots.

    Un pari SANS prediction n'a pas d'avantage estime : il reste compte tant
    qu'aucune borne d'avantage n'est posee, et sort des qu'il y en a une.
    """
    mots: list[str] = []
    garde = pd.Series(True, index=d.index)
    if isinstance(periode, int):
        garde &= d["quand"] >= pd.Timestamp(maintenant_).normalize() - pd.Timedelta(days=periode - 1)
        mots.append(f"{periode} derniers jours")
    elif periode == "dates" and dates and len(dates) == 2:
        debut, fin = pd.Timestamp(dates[0]), pd.Timestamp(dates[1]) + pd.Timedelta(days=1)
        garde &= (d["quand"] >= debut) & (d["quand"] < fin)
        mots.append(f"du {dates[0]:%d/%m} au {dates[1]:%d/%m}")
    for dimension, choix in (listes or {}).items():
        if choix:
            garde &= etiquette(d, dimension).isin(choix)
            mots.append(", ".join(choix))
    for valeurs, bas, haut, nom, ecrire in (
            (d["Cote"], cote_min, cote_max, "cote", cote),
            (avantage(d), av_min, av_max, "avantage", lambda v: pourcent(v, 1))):
        if bas is not None:
            garde &= valeurs >= bas
        if haut is not None:
            garde &= valeurs <= haut
        if bas is not None or haut is not None:
            mots.append(f"{nom} " + " ".join(
                m for m in (f"dès {ecrire(bas)}" if bas is not None else "",
                            f"jusqu'à {ecrire(haut)}" if haut is not None else "") if m))
    if ratio in ("Oui", "Non") and "Ratio Odds" in d.columns:
        garde &= d["Ratio Odds"] == ratio
        mots.append(f"ratio odds : {ratio.lower()}")
    return d[garde].reset_index(drop=True), mots


def barre(d: pd.DataFrame) -> pd.DataFrame:
    """Pose la rangee de filtres et rend les paris retenus."""
    if d.empty:
        return d
    ss = st.session_state
    ss.setdefault("pref_f_periode", "Toute la saison")
    with st.container(horizontal=True, vertical_alignment="center", key="filtres"):
        st.segmented_control("Période", list(PERIODES), key="pref_f_periode",
                             label_visibility="collapsed")
        periode = PERIODES.get(ss.get("pref_f_periode"))
        dates = None
        if periode == "dates":
            dates = st.date_input("Du … au …", value=(d["quand"].min().date(),
                                                      d["quand"].max().date()),
                                  key="pref_f_dates", format="DD/MM/YYYY",
                                  label_visibility="collapsed", width=230)
        with st.popover("Filtres", icon=":material/filter_alt:"):
            listes = {}
            for dimension, cle in _LISTES.items():
                presents = etiquette(d, dimension).dropna()
                options = list(dict.fromkeys(presents.value_counts().index))
                # Un choix fait sur une autre saison peut ne plus exister ici.
                if ss.get(f"pref_f_{cle}"):
                    ss[f"pref_f_{cle}"] = [v for v in ss[f"pref_f_{cle}"] if v in options]
                listes[dimension] = st.multiselect(
                    dimension, options, key=f"pref_f_{cle}", placeholder="Tous",
                    format_func=lambda v: circuit(v))
            c1, c2 = st.columns(2)
            cote_min = c1.number_input("Cote, de", 1.0, 1000.0, None, 0.1, key="pref_f_cote_min")
            cote_max = c2.number_input("à", 1.0, 1000.0, None, 0.1, key="pref_f_cote_max")
            c1, c2 = st.columns(2)
            av_min = c1.number_input("Avantage %, de", -100.0, 1000.0, None, 1.0,
                                     key="pref_f_av_min")
            av_max = c2.number_input("à ", -100.0, 1000.0, None, 1.0, key="pref_f_av_max")
            ratio = st.radio("Ratio odds", ["Tous", "Oui", "Non"], key="pref_f_ratio",
                             horizontal=True)
        retenus, mots = appliquer(d, maintenant(), periode, dates, listes, cote_min,
                                  cote_max, av_min, av_max, ratio)
        if mots:
            st.button("Effacer", on_click=_effacer, type="tertiary", icon=":material/close:")
        texte = pluriel(len(retenus), "pari")
        if mots:
            texte += f" sur {nombre(len(d))}"
        poser(f"<span class='tn-note'>{texte}</span>")
    return retenus
