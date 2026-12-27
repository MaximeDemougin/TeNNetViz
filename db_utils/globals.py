import streamlit as st

from demo import active as demo_active

# Sur la base fictive (TENNETVIZ_DEMO), aucun identifiant n'est necessaire --
# et n'en lire aucun garantit qu'on ne touche pas a la vraie base.
DB_URL = "" if demo_active() else st.secrets["db_url"]
