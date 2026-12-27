"""Les couleurs du site, en deux jeux : sombre et clair.

Les teintes qui portent un sens (gain / perte, surfaces, saisons) ont ete
passees au validateur de palette : separation pour un daltonien et contraste
sur leur fond, dans les deux jeux. Une couleur ne porte jamais un sens toute
seule -- le signe, le mot ou la fleche est toujours ecrit a cote.
"""

from __future__ import annotations

import streamlit as st

SOMBRE = {
    "nom": "dark",
    "fond": "#0F1518",
    "carte": "#161E21",
    "creux": "#1D272B",
    "trait": "#2B373C",
    "grille": "#222D31",
    "encre": "#E9EFEE",
    "encre2": "#9FAFB1",
    "encre3": "#75878A",
    "accent": "#2AAE8C",
    "gain": "#2AAE8C",
    "gain_texte": "#3CC7A2",
    "perte": "#E2574C",
    "perte_texte": "#F07F75",
    "alerte": "#E0A030",
    "attendu": "#9FAFB1",
    "neutre": "#4B5B60",
    "dur": "#4A90E2",
    "terre": "#C4552D",
    "gazon": "#7DAE3A",
    "saison1": "#26AB88",
    "saison2": "#D9822B",
    "saison3": "#8D86EA",
    "voile": "rgba(255,255,255,0.04)",
}

CLAIR = {
    "nom": "light",
    "fond": "#F4F7F6",
    "carte": "#FFFFFF",
    "creux": "#EDF2F0",
    "trait": "#D3DCDA",
    "grille": "#E4EAE8",
    "encre": "#14201F",
    "encre2": "#54676A",
    "encre3": "#6D7F82",
    "accent": "#0B8A6B",
    "gain": "#0F9A78",
    "gain_texte": "#0A7359",
    "perte": "#D2443A",
    "perte_texte": "#B5342B",
    "alerte": "#B87708",
    "attendu": "#54676A",
    "neutre": "#A9B7B9",
    "dur": "#2F78CF",
    "terre": "#A8431C",
    "gazon": "#7A9C1F",
    "saison1": "#0F9A78",
    "saison2": "#C77A12",
    "saison3": "#6A5FD6",
    "voile": "rgba(10,30,28,0.04)",
}

#: Nom affiche d'une surface -> son jeton. Tout ce qui n'y est pas (moquette,
#: surface inconnue) prend le gris neutre : une couleur inventee ferait
#: croire a une quatrieme categorie qui compte.
SURFACES = {"Dur": "dur", "Terre battue": "terre", "Gazon": "gazon"}


def jetons() -> dict:
    """Le jeu de couleurs du theme choisi par le visiteur (sombre par defaut)."""
    try:
        clair = st.context.theme.type == "light"
    except Exception:
        clair = False
    return CLAIR if clair else SOMBRE


def couleur_surface(surface, j: dict | None = None) -> str:
    j = j or jetons()
    return j[SURFACES.get(str(surface), "neutre")]


def transparent(hexa: str, opacite: float) -> str:
    """« #2AAE8C » -> « rgba(42,174,140,0.1) »."""
    h = hexa.lstrip("#")
    r, v, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{v},{b},{opacite})"
