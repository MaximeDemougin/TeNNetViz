"""Exploration libre : glisser des colonnes pour faire ses propres graphiques."""

from __future__ import annotations

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from apparence.composants import note, vide
from apparence.jetons import jetons
from session import paris_en_cours, paris_regles


@st.cache_data(ttl=300, show_spinner=False)
def _page(df: pd.DataFrame, theme: str) -> str:
    # Import differe : pygwalker est lourd et ne sert qu'ici.
    import pygwalker as pyg

    # `pyg.walk` ne s'affiche PAS dans une page : il ouvre un petit serveur sur
    # la machine qui heberge le site et rend la main sans rien montrer.
    return pyg.to_html(df, appearance=theme)


def afficher() -> None:
    source = st.segmented_control("Quels paris", ["Réglés", "En cours", "Les deux"],
                                  default="Réglés", key="pref_explorer") or "Réglés"
    lots = []
    if source != "En cours":
        lots.append(paris_regles().assign(Statut="Réglé"))
    if source != "Réglés":
        lots.append(paris_en_cours().assign(Statut="En cours"))
    lots = [x for x in lots if len(x)]
    if not lots:
        vide("Aucun pari à explorer")
        return
    df = pd.concat(lots, ignore_index=True)
    note(f"{len(df)} paris. Glisse une colonne vers un axe, une couleur ou un filtre pour "
         "dessiner. Les montants sont en euros, tels qu'en base.")
    with st.spinner("Préparation de l'outil…"):
        components.html(_page(df, jetons()["nom"]), height=950, scrolling=True)
