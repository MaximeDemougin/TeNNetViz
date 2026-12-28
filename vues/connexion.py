"""L'ecran de connexion."""

import streamlit as st
import streamlit.components.v1 as components

from apparence import court
from apparence.composants import poser
from login_ui.utils import check_usr_pass


def afficher() -> None:
    with st.container(key="scene"):
        components.html(court.scene(), height=600)
    _, milieu, _ = st.columns([1, 1.05, 1])
    with milieu, st.container(key="connexion"):
        poser("<div class='tn-enseigne'><span class='tn-balle'></span><span>TeNNet</span></div>")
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
