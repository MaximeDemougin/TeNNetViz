"""Le mode presentation est une PROMESSE : pas un euro, pas un nom de compte.

Il existe pour montrer le site a quelqu'un. Une seule somme oubliee dans une
infobulle ou une case de tableau et la promesse est rompue -- on relit donc
tout ce que la page envoie au navigateur, figures et tableaux compris.
"""

import pytest

from affichage import CLE_PRESENTATION, CLE_UNITE, EUROS, nombre
from outils import BANKROLL, VUES, chemin, octets, ouvrir

#: Le signe « € », tel quel et tel que JSON l'ecrit dans une figure.
EURO = ("€".encode(), b"\\u20ac", b"&euro;")
REGLAGES = [{}, {"pref_en_cours": "Liste"}, {"pref_en_cours": "Tableau"},
            {"pref_av_mode": "Tableau", "pref_av_quoi": "Tous les matchs"},
            {"pref_groupe": "Mois"}, {"pref_groupe": "Jour"},
            {"pref_axe": "Par jour", "pref_hasard": True, "pref_reperes": True}]


@pytest.fixture(autouse=True)
def _base_fictive(monkeypatch):
    monkeypatch.setenv("TENNETVIZ_DEMO", "1")


def _sans_euro(at, ou):
    vu = octets(at)
    for signe in EURO:
        i = vu.find(signe)
        assert i < 0, f"{ou} : un euro s'affiche -- …{vu[max(0, i - 90):i + 12]!r}"
    assert b"NOMDUCOMPTE" not in vu, f"{ou} : le nom du compte s'affiche"
    for ecrite in (str(BANKROLL), nombre(BANKROLL)):
        assert ecrite.encode() not in vu, f"{ou} : la bankroll s'affiche"


@pytest.mark.parametrize("fichier,vue", VUES)
def test_aucune_vue_ne_montre_un_euro(fichier, vue):
    # L'unite « Euros » est demandee : la presentation doit passer outre.
    at = ouvrir(fichier, vue, **{CLE_PRESENTATION: True, CLE_UNITE: EUROS})
    _sans_euro(at, f"{fichier}?vue={vue}")


@pytest.mark.parametrize("reglage", REGLAGES)
@pytest.mark.parametrize("vue", ["en-cours", "a-venir", "historique"])
def test_ni_dans_les_autres_affichages(vue, reglage):
    at = ouvrir("ecrans/paris.py", vue, **{CLE_PRESENTATION: True, **reglage})
    _sans_euro(at, f"paris?vue={vue} {reglage}")


def test_ni_dans_le_detail_d_un_match():
    at = ouvrir("ecrans/paris.py", "en-cours", **{CLE_PRESENTATION: True})
    next(b for b in at.button if b.label == "Voir le détail").click().run()
    assert not at.exception
    _sans_euro(at, "détail d'un match")


def test_ni_sur_la_barre_du_haut():
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(chemin("app.py"), default_timeout=60)
    at.session_state[CLE_PRESENTATION] = True
    at.session_state["username"] = "NOMDUCOMPTE"
    at.session_state["logged_in"] = True
    at.session_state["ID_USER"] = 1
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    _sans_euro(at, "barre du haut")
    assert "Système".encode() not in octets(at)


def test_les_exports_disparaissent():
    """Un CSV exporte sortirait du site avec ses montants."""
    at = ouvrir("ecrans/paris.py", "historique", **{CLE_PRESENTATION: True})
    assert b"Exporter en CSV" not in octets(at)
    assert b"Exporter en CSV" in octets(ouvrir("ecrans/paris.py", "historique"))


def test_le_filet_voit_bien_un_euro():
    """Contre-epreuve : sans le mode, les memes pages en sont pleines. Un test
    qui ne trouverait jamais rien ne protegerait rien."""
    for fichier, vue in (("ecrans/aujourdhui.py", None), ("ecrans/paris.py", "historique"),
                         ("ecrans/performance.py", "courbe"), ("ecrans/live.py", None)):
        assert any(s in octets(ouvrir(fichier, vue)) for s in EURO), (fichier, vue)
