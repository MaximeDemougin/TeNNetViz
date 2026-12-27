"""De quoi ouvrir une page du site dans un test, sur la base FICTIVE."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

#: Toutes les vues du site : (fichier, vue ou None).
VUES = [
    ("ecrans/aujourdhui.py", None),
    *[("ecrans/paris.py", v) for v in ("en-cours", "a-venir", "historique")],
    *[("ecrans/performance.py", v) for v in
      ("courbe", "calendrier", "segments", "joueurs", "risque", "modele", "film")],
    ("ecrans/live.py", None),
    ("ecrans/match.py", None),
    *[("ecrans/systeme.py", v) for v in ("sante", "cotes", "couverture")],
]


def chemin(relatif: str) -> str:
    """Un fichier du site, en absolu : les versions recentes de Streamlit
    lisent un chemin relatif depuis le dossier du TEST."""
    return str(Path(__file__).resolve().parent.parent / relatif)


#: Assez longue pour ne pas tomber par hasard dans un identifiant technique.
BANKROLL = 739184625


def ouvrir(fichier: str, vue: str | None = None, **etat) -> AppTest:
    at = AppTest.from_file(chemin(fichier), default_timeout=60)
    at.session_state["logged_in"] = True
    at.session_state["ID_USER"] = 1
    at.session_state["username"] = "NOMDUCOMPTE"
    at.session_state["bankroll_cached"] = BANKROLL
    for cle, valeur in etat.items():
        at.session_state[cle] = valeur
    if vue:
        at.query_params["vue"] = vue
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def octets(at) -> bytes:
    """TOUT ce que la page envoie au navigateur, mis bout a bout : textes,
    HTML, tableaux (cases mises en forme comprises), figures."""
    morceaux = []

    def _descendre(noeud):
        proto = getattr(noeud, "proto", None)
        if hasattr(proto, "SerializeToString"):
            morceaux.append(proto.SerializeToString())
        for enfant in getattr(noeud, "children", {}).values():
            _descendre(enfant)

    _descendre(at._tree)
    return b"\n".join(morceaux)


def texte(at) -> str:
    return octets(at).decode("utf-8", errors="ignore")


def pari(i: int, gain: float = 10.0, quand="2026-05-01 12:00", **autres) -> dict:
    """Une ligne telle que `data.prepare_bets_data` la rend. Valeurs INVENTEES."""
    return {
        "ID_MATCH": f"m{i}", "Match": f"Joueur {i} A. - Adverse {i} B.",
        "player_bet": f"Joueur {i} A.", "Date": pd.Timestamp(quand), "Compétition": "Atp",
        "Tournoi": "Open de Valmer", "Level": "ATP 250/500", "Round": "Finale",
        "Surface": "Dur", "Score": "6-4 6-4", "Type de tournoi": "Atp - ATP 250/500",
        "Ratio Odds": "Non", "ID_TENNET": 1.0, "Mise": 10.0, "Prédiction": 1.8,
        "Gains net": gain, "Marge attendue": 1.0, "Cote": 2.0, "Cumulative Gains": gain,
        **autres}
