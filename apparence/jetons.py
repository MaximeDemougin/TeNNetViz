"""Les couleurs du site, en deux jeux : la nuit et le jour.

Tout vient d'un court. Le fond est le bleu des tribunes le soir ; le jaune est
celui de la balle, et il dit « gagne » ; les trois aplats sont ceux des
surfaces. Pas de degrade, pas de lueur : un court est peint.

Une couleur ne porte jamais un sens toute seule -- le signe, le mot ou la
fleche est toujours ecrit a cote. Une teinte qui ecrit du TEXTE tient 4,5:1 sur
tous les fonds du site : `tests/test_lisibilite.py` le calcule.
"""

from __future__ import annotations

import streamlit as st

#: Les aplats des surfaces, les memes le jour et la nuit : un court ne change
#: pas de couleur quand on allume les projecteurs. Du blanc s'y ecrit partout.
TERRAINS = {"terrain_dur": "#2459CC", "terrain_terre": "#B94718",
            "terrain_gazon": "#2F7A35", "terrain_neutre": "#5A6B8C"}

SOMBRE = {
    "nom": "dark",
    "fond": "#0C1C40",
    "carte": "#142A5C",
    "creux": "#1D3670",
    "trait": "#3A5287",
    "grille": "#24396F",
    "ligne": "#F4F7FF",
    "encre": "#F4F7FF",
    "encre2": "#BCC9E6",
    "encre3": "#A3B3D8",
    "accent": "#DDF247",
    "sur_accent": "#0C1C40",
    "balle": "#DDF247",
    "gain": "#DDF247",
    "gain_texte": "#DDF247",
    "perte": "#FF7F6E",
    "perte_texte": "#FF9A8B",
    "alerte": "#FFC145",
    "alerte_texte": "#FFC145",
    "attendu": "#BCC9E6",
    "neutre": "#7388B8",
    "dur": "#5B8DF5",
    "terre": "#EE7A45",
    "gazon": "#5DB861",
    "saison1": "#DDF247",
    "saison2": "#7FB0FF",
    "saison3": "#FF9F6B",
    "back": "#8FBAFF", "back_b": "#C4D9FF",
    "lay": "#FF9DBE", "lay_b": "#FFCBDD",
    "books": "#DDF247", "books_b": "#EEF9A6",
    "atp": "#A9C6FF", "wta": "#F3B1E2",
    "perime": "#FF9A8B",
    "voile": "rgba(255,255,255,0.06)",
    **TERRAINS,
}

CLAIR = {
    "nom": "light",
    "fond": "#FFFFFF",
    "carte": "#EEF2FB",
    "creux": "#E1E8F6",
    "trait": "#BAC7E0",
    "grille": "#DDE5F3",
    "ligne": "#0C1C40",
    "encre": "#0C1C40",
    "encre2": "#43547E",
    "encre3": "#54658E",
    "accent": "#2459CC",
    "sur_accent": "#FFFFFF",
    "balle": "#DDF247",
    "gain": "#2C7F31",
    "gain_texte": "#1D6B23",
    "perte": "#C73B1D",
    "perte_texte": "#A92D12",
    "alerte": "#C07A00",
    "alerte_texte": "#7F4F00",
    "attendu": "#43547E",
    "neutre": "#8595B8",
    "dur": "#2459CC",
    "terre": "#B94718",
    "gazon": "#2F7A35",
    "saison1": "#2459CC",
    "saison2": "#B94718",
    "saison3": "#2F7A35",
    "back": "#1E50BC", "back_b": "#5F85D2",
    "lay": "#A92B62", "lay_b": "#C96591",
    "books": "#1D6B23", "books_b": "#4F9A55",
    "atp": "#2C4FB8", "wta": "#8D3A97",
    "perime": "#A92D12",
    "voile": "rgba(12,28,64,0.05)",
    **TERRAINS,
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


def couleur_terrain(surface) -> str:
    """L'aplat d'une surface, celui sur lequel on ecrit en blanc."""
    return TERRAINS["terrain_" + SURFACES.get(str(surface), "neutre")]


def transparent(hexa: str, opacite: float) -> str:
    """« #2AAE8C » -> « rgba(42,174,140,0.1) »."""
    h = hexa.lstrip("#")
    r, v, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{v},{b},{opacite})"
