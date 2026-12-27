"""Un tableau, avec des nombres a la francaise et le tri qui reste juste.

La mise en forme passe par un Styler : la case MONTRE « +12,30 € » mais garde
12.3, donc un clic sur l'entete trie des nombres et non du texte.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from affichage import argent, cote, nombre, pourcent, presentation
from apparence.jetons import jetons
from utils import to_csv_bytes

#: Au-dela, on ne colore plus : le Styler ecrit une regle par case.
LIGNES_COLOREES_MAX = 4000
pd.set_option("styler.render.max_elements", 5_000_000)

FORMATS = {
    "argent": lambda v: argent(v, signe=True),
    "argent2": lambda v: argent(v, 2, signe=True),
    "mise": lambda v: argent(v),
    "mise2": lambda v: argent(v, 2),
    "pourcent": lambda v: pourcent(v, 1, True),
    "part": lambda v: pourcent(v, 0),
    "cote": cote,
    "libre": lambda v: "—" if v is None or v != v else f"{v:.4g}",
    "nombre": lambda v: nombre(v),
}


def tableau(df: pd.DataFrame, cle: str, formats: dict[str, str], colorer=(),
            colonnes: dict | None = None, selection: bool = False,
            hauteur: int | None = None, export: str | None = None):
    """Pose le tableau ; rend l'indice de la ligne choisie, ou None."""
    j = jetons()

    def _teinte(v):
        try:
            v = float(v)
        except (TypeError, ValueError):
            return ""
        if v != v or v == 0:
            return ""
        return f"color:{j['gain_texte'] if v > 0 else j['perte_texte']};font-weight:600"

    presents = {c: FORMATS[f] for c, f in formats.items() if c in df.columns}
    style = df.style.format(presents, na_rep="—")
    teintes = [c for c in colorer if c in df.columns]
    if teintes and len(df) <= LIGNES_COLOREES_MAX:
        style = style.map(_teinte, subset=teintes)
    options = {"on_select": "rerun", "selection_mode": "single-row"} if selection else {}
    # A sa taille tant qu'il tient a l'ecran ; au-dela, il defile sur place.
    taille = hauteur or ("content" if len(df) <= 15 else 560)
    etat = st.dataframe(style, hide_index=True, width="stretch", height=taille,
                        column_config=colonnes, key=cle, **options)
    if export and not presentation():
        st.download_button("Exporter en CSV", to_csv_bytes(df), file_name=export,
                           mime="text/csv", key=f"{cle}_csv", icon=":material/download:")
    if selection:
        lignes = etat["selection"]["rows"]
        if lignes and lignes[0] < len(df):
            return lignes[0]
    return None
