"""L'ecran de connexion."""

import base64
from functools import lru_cache
from pathlib import Path

import streamlit as st

from apparence.composants import poser
from login_ui.utils import check_usr_pass


@lru_cache(maxsize=1)
def _logo() -> str:
    brut = (Path(__file__).resolve().parent.parent / "static" / "marque.png").read_bytes()
    return base64.b64encode(brut).decode()


def afficher() -> None:
    _, milieu, _ = st.columns([1, 1.1, 1])
    with milieu:
        st.space("large")
        st.space("large")
        poser("<div style='display:flex;align-items:center;gap:.9rem;margin-bottom:.4rem'>"
              f"<img src='data:image/png;base64,{_logo()}' alt='' width='64' height='64'>"
              "<div style='font-size:2.1rem;font-weight:720;letter-spacing:-.03em;"
              "font-variation-settings:\"wdth\" 112'>TeNNet</div></div>")
        with st.form("connexion", border=False):
            nom = st.text_input("Identifiant", autocomplete="username")
            passe = st.text_input("Mot de passe", type="password",
                                  autocomplete="current-password")
            envoyer = st.form_submit_button("Se connecter", type="primary", width="stretch")
        if not envoyer:
            return
        valide, ident = check_usr_pass(nom, passe)
        if not valide:
            st.error("Identifiant ou mot de passe incorrect.")
            return
        st.session_state["logged_in"] = True
        st.session_state["username"] = nom
        st.session_state["ID_USER"] = ident
        st.rerun()
