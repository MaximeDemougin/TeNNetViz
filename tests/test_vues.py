"""Chaque vue s'ouvre, avec ZERO, un, deux ou beaucoup de paris.

Le cas qui compte est le debut de saison : le 31 decembre le site s'ouvre sur
une saison de zero pari, puis d'un, puis de deux. C'est la que les pages
d'avant tombaient -- un curseur aux bornes egales, un regroupement vide.
"""

import pandas as pd
import pytest

import data
from apparence import graphiques
from calculs import preparer
from outils import VUES, chemin, ouvrir, pari, texte
from utils import now_paris
from vues import calendrier, fiche


@pytest.fixture(autouse=True)
def _base_fictive(monkeypatch):
    monkeypatch.setenv("TENNETVIZ_DEMO", "1")


@pytest.mark.parametrize("fichier,vue", VUES)
def test_chaque_vue_s_ouvre_sur_une_saison_pleine(fichier, vue):
    ouvrir(fichier, vue, saison=str(now_paris().year))


@pytest.mark.parametrize("combien", [0, 1, 2, 5])
@pytest.mark.parametrize("fichier,vue", [v for v in VUES if v[0] in (
    "ecrans/aujourdhui.py", "ecrans/paris.py", "ecrans/performance.py")
    and v[1] != "a-venir"] + [("ecrans/systeme.py", "sante")])
def test_chaque_vue_tient_en_debut_de_saison(monkeypatch, fichier, vue, combien):
    vrai = data.prepare_bets_data

    def debut(user_id, finished=True):
        t = vrai(user_id, finished)
        return t.head(combien).reset_index(drop=True) if finished else t

    monkeypatch.setattr(data, "prepare_bets_data", debut)
    at = ouvrir(fichier, vue)
    if combien == 0 and fichier != "ecrans/systeme.py":
        assert "Aucun pari réglé" in texte(at) or vue == "en-cours"


def test_le_31_decembre_la_saison_2027_est_a_SA_place():
    """La base range les derniers matchs de decembre dans la saison suivante.
    Le calendrier de 2027 doit alors etre celui de 2027 -- pas une annee 2026
    vide avec un carre au bout."""
    jours = pd.DataFrame({"jour": pd.to_datetime(["2026-12-31"]), "paris": [2],
                          "mise": [20.0], "gain": [5.0], "attendu": [1.0]})
    (annee, du), = calendrier.par_annee(jours, "2027")
    assert annee == 2027 and len(du) == 1
    fig = graphiques.calendrier(du, annee)
    assert "31 déc." in fig.data[0].text[3][0], "le premier jour ouvre la grille"
    balles = fig.data[2]
    assert (list(balles.x), list(balles.y)) == ([0], [3]), "une balle, au jeudi de la 1re semaine"
    deux = pd.concat([jours, jours.assign(jour=pd.Timestamp("2025-06-01"))])
    assert [a for a, _ in calendrier.par_annee(deux, "Toutes")] == [2026, 2025]


def test_une_courbe_d_un_seul_jour_a_des_heures():
    d = preparer(pd.DataFrame([pari(i, quand=f"2026-12-31 {h}") for i, h in
                               enumerate(("09:10", "11:40", "15:20"))]))
    fig = graphiques.courbe(d, "date")
    assert fig.layout.xaxis.ticktext[0].startswith("10:00"), fig.layout.xaxis.ticktext


def test_trois_paris_gagnes_ne_font_pas_un_ROI(monkeypatch):
    trois = pd.DataFrame([pari(i, quand=now_paris()) for i in range(3)])
    monkeypatch.setattr(data, "prepare_bets_data",
                        lambda u, finished=True: trois if finished else pd.DataFrame())
    vu = texte(ouvrir("ecrans/aujourdhui.py"))
    assert "3 paris" in vu and "ROI" not in vu and "+100,0" not in vu


def test_rien_en_cours_et_rien_de_regle(monkeypatch):
    """Le jour zero complet : la page d'accueil dit quoi, pas une page vide."""
    monkeypatch.setattr(data, "prepare_bets_data", lambda u, finished=True: pd.DataFrame())
    monkeypatch.setattr(data, "load_future_matchs", lambda: pd.DataFrame())
    vu = texte(ouvrir("ecrans/aujourdhui.py"))
    assert "Rien en jeu" in vu and "Aucun pari réglé" in vu


@pytest.mark.parametrize("fichier,vue", [("ecrans/paris.py", "en-cours"),
                                         ("ecrans/paris.py", "a-venir")])
def test_le_detail_d_un_match_s_ouvre(fichier, vue):
    at = ouvrir(fichier, vue)
    bouton = next(b for b in at.button if b.label == "Détail")
    bouton.click().run()
    assert not at.exception, [e.value for e in at.exception]
    vu = texte(at)
    assert "Voir sur Flashscore" in vu
    assert "Ce que le modèle a regardé" in vu


def test_une_base_injoignable_se_DIT_et_ne_passe_pas_pour_zero_pari(monkeypatch):
    def panne(uid, finished=True):
        raise RuntimeError("Access denied for user 'secret'@'10.0.0.1'")

    monkeypatch.setattr(data, "prepare_bets_data", panne)
    for fichier, vue in (("ecrans/aujourdhui.py", None), ("ecrans/performance.py", "courbe"),
                         ("ecrans/paris.py", "historique"), ("ecrans/paris.py", "en-cours")):
        at = ouvrir(fichier, vue)
        vu = texte(at)
        assert any("injoignable" in x.value for x in at.error), (fichier, vue)
        assert "Aucun pari" not in vu and "secret" not in vu, (fichier, vue)


def test_une_ligne_cochee_n_ouvre_sa_fiche_qu_une_fois(monkeypatch):
    """La case reste cochee quand on referme : changer un reglage ensuite ne
    doit pas rouvrir la fenetre."""
    ouvertes = []
    monkeypatch.setattr(fiche, "demander", ouvertes.append)
    ligne = pd.Series({"ID_MATCH": "m1"})
    for choix in (None, 3, 3, 3, None, 3, 5):
        fiche.au_choix(None if choix is None else ligne, "essai", choix)
    assert len(ouvertes) == 3


@pytest.mark.parametrize("cle,valeur,attendu", [
    ("pref_en_cours", "Liste", "tn-paris"), ("pref_en_cours", "Tableau", "Avantage")])
def test_les_trois_affichages_des_paris_en_cours(cle, valeur, attendu):
    assert attendu in texte(ouvrir("ecrans/paris.py", "en-cours", **{cle: valeur}))


def test_les_scenarios_gardes_se_comparent():
    at = ouvrir("ecrans/performance.py", "risque")
    next(b for b in at.button if b.label == "Garder pour comparer").click().run()
    assert not at.exception
    at.selectbox(key="pref_mc_mode").set_value("Kelly").run()
    assert not at.exception, [e.value for e in at.exception]
    t = next(d.value for d in at.dataframe if "Scénario" in d.value.columns)
    assert len(t) == 2, t


# ── Rien sans connexion ───────────────────────────────────────────────


@pytest.mark.parametrize("fichier,vue", VUES)
def test_AUCUNE_vue_ne_montre_rien_sans_connexion(fichier, vue):
    """Un lien direct ne doit pas contourner l'ecran de connexion."""
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(chemin(fichier), default_timeout=60)
    at.session_state["logged_in"] = False
    if vue:
        at.query_params["vue"] = vue
    at.run()
    assert not at.exception
    assert [i.value for i in at.info] == ["Connecte-toi pour voir cette page."]
    assert not at.dataframe and not at.metric and "tn-" not in texte(at)


def test_le_dossier_ne_s_appelle_PAS_pages():
    """Un dossier `pages/` est servi par Streamlit AVANT `app.py` : sur un
    serveur qui vient de demarrer, chaque page y repondrait sans passer par
    la connexion, et sans la feuille de style."""
    from pathlib import Path

    assert not (Path(__file__).resolve().parent.parent / "pages").exists()


def test_l_entree_du_site_demande_la_connexion(monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.delenv("TENNETVIZ_DEMO")
    monkeypatch.delenv("TENNETVIZ_DEV_AUTO_LOGIN", raising=False)
    at = AppTest.from_file(chemin("app.py"), default_timeout=60).run()
    assert not at.exception, [e.value for e in at.exception]
    assert [t.label for t in at.text_input] == ["Identifiant", "Mot de passe"]
    assert "En jeu" not in texte(at)


def test_l_entree_du_site_connectee():
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(chemin("app.py"), default_timeout=60).run()
    assert not at.exception, [e.value for e in at.exception]
    vu = texte(at)
    assert "Données fictives" in vu, "la base fictive doit toujours se dire"
    assert "En jeu" in vu


def test_se_connecter_ouvre_le_site_et_un_mauvais_mot_de_passe_non(monkeypatch):
    from streamlit.testing.v1 import AppTest

    from vues import connexion

    monkeypatch.delenv("TENNETVIZ_DEMO")
    monkeypatch.setattr(connexion, "check_usr_pass",
                        lambda nom, passe: (passe == "juste", 7 if passe == "juste" else None))
    lus = []
    monkeypatch.setattr(data, "prepare_bets_data",
                        lambda uid, finished=True: lus.append(uid) or pd.DataFrame())
    monkeypatch.setattr(data, "saisons_disponibles", lambda uid: ["2027", "2026"])
    monkeypatch.setattr(data, "load_bankroll", lambda uid: 0)
    for f in ("load_future_matchs", "load_future_matchs_missing_betfair"):
        monkeypatch.setattr(data, f, lambda *a, **k: pd.DataFrame())
    monkeypatch.setattr(data, "load_odds_latest_maj_time", lambda: None)

    at = AppTest.from_file(chemin("app.py"), default_timeout=60).run()
    at.text_input[0].set_value("moi")
    at.text_input[1].set_value("faux")
    at.button[0].click().run()
    assert [x.value for x in at.error] == ["Identifiant ou mot de passe incorrect."]
    assert lus == [] and "Rien en jeu" not in texte(at)

    at.text_input[1].set_value("juste")
    at.button[0].click().run()
    assert not at.exception, [e.value for e in at.exception]
    assert "Rien en jeu" in texte(at)
    assert set(lus) == {7}, "les paris lus sont ceux du compte connecte"
    assert at.session_state["saison"] == "2027", "la saison la plus recente par defaut"
