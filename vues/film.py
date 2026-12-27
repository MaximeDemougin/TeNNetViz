"""Le film de la saison : la courbe se rejoue au-dessus d'un court dont la
surface change avec le calendrier."""

from __future__ import annotations

import streamlit as st
import streamlit.components.v1 as components

from affichage import en_unites
from apparence import court, graphiques
from apparence.composants import note, vide
from session import nom_de_la_saison

JOURS_MIN = 3


def afficher(d) -> None:
    if d["quand"].dt.normalize().nunique() < JOURS_MIN:
        vide("Le film commence bientôt",
             f"Il faut au moins {JOURS_MIN} journées de paris réglés pour qu'il y ait une "
             "histoire à raconter. Le menu « Saison » rejoue les saisons passées.")
        return
    donnees = court.donnees_du_film(d, nom_de_la_saison().capitalize(), en_unites())
    hauteur = 560 if graphiques._etroit() else 640
    with st.container(key="film"):
        components.html(court.page(donnees), height=hauteur)
    note("Les filtres du dessus s'appliquent au film. La piste du bas porte les couleurs des "
         "surfaces : attrape-la pour aller à un moment précis.")
