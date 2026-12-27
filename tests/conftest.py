"""Pytest configuration: prepare Streamlit session_state before tests import data.py."""

import os
import sys

import streamlit as st

PROJECT_PATH = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_PATH not in sys.path:
    sys.path.insert(0, PROJECT_PATH)

# data.py reads st.session_state["project_path"] at import time.
try:
    st.session_state["project_path"] = PROJECT_PATH
except Exception:
    # Streamlit raises outside a script run; fall back to a plain dict shim.
    class _SS(dict):
        def __getattr__(self, k):
            return self.get(k)

        def __setattr__(self, k, v):
            self[k] = v

    st.session_state = _SS({"project_path": PROJECT_PATH})  # type: ignore[attr-defined]


# La suite ne se connecte JAMAIS a la base. Sans `secrets.toml`, l'import de
# `db_utils` echouait et trois fichiers de tests ne se lancaient meme pas ; une
# adresse factice suffit, et aucune requete ne peut y aboutir.
try:
    st.secrets["db_url"]
except Exception:
    st.secrets = {"db_url": "mysql+pymysql://factice:factice@127.0.0.1:1/"}  # type: ignore


def _reparer_les_selecteurs_segmentes() -> None:
    """`AppTest` 1.52 ne sait pas REJOUER un `segmented_control`.

    Son `ButtonGroup` ne connait que `st.feedback` : il compare du texte a des
    messages protobuf et attend une liste la ou un choix simple rend une
    valeur. Le premier passage marche, le second leve. On corrige l'outil de
    test, pas le site ; les versions recentes n'en ont pas besoin.
    """
    from streamlit.testing.v1.element_tree import ButtonGroup

    def indices(self):
        valeur = self.value
        choisies = valeur if isinstance(valeur, (list, tuple)) else (
            [] if valeur is None else [valeur])
        textes = [getattr(o, "content", o) for o in self.options]
        ecrits = [self.format_func(v) for v in choisies]
        return [textes.index(getattr(t, "content", t)) for t in ecrits]

    ButtonGroup.indices = property(indices)


_reparer_les_selecteurs_segmentes()
