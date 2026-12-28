"""Le serveur du nouveau site.

Il s'installe AVANT tout import de donnees : c'est cette ligne qui fait que
Streamlit n'est jamais charge (voir `memoire.py`).
"""

import os

os.environ["TENNETVIZ_HOTE"] = "web"
