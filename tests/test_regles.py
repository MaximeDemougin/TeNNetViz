"""Ce que le site signale -- et ce qu'il ne crie plus pour rien."""

import pandas as pd
import pytest

from calculs import preparer
from outils import pari
from regles import AGIR, OK, SURVEILLER, points, quand, retards
from vues.cotes import avantage_du_lay
from vues.en_cours import moment
from vues.filtres import appliquer

M = pd.Timestamp("2026-05-10 12:00")


def _titres(liste, niveau):
    return [p.titre for p in liste if p.niveau == niveau]


def _en_cours(*heures):
    return pd.DataFrame([pari(i, quand=M - pd.Timedelta(hours=h)) for i, h in enumerate(heures)])


def test_un_match_non_regle_depuis_un_jour_demande_d_agir():
    p = points(preparer(pd.DataFrame()), _en_cours(30, 8, 1), M)
    assert _titres(p, AGIR) == ["1 match non réglé depuis plus de 24 h"]
    assert _titres(p, SURVEILLER) == ["1 match en attente de résultat"]


def test_un_match_parie_trois_fois_ne_compte_qu_une_fois():
    t = pd.concat([_en_cours(30)] * 3)
    assert len(retards(t, M)) == 1


def test_les_retards_du_plus_recent_au_plus_ancien():
    """L'ordre du TEMPS : en texte, « 30/04 » passerait avant « 09/05 »."""
    assert list(retards(_en_cours(24 * 10, 26, 24 * 5), M)["heures"]) == [26, 120, 240]


def test_gagner_40_pour_cent_a_2_50_n_est_pas_une_alerte():
    """L'ancienne regle « winrate sous 48 % » sonnait ici : 40 % de reussite a
    2.60 de cote est pourtant un bon resultat."""
    t = pd.DataFrame([pari(i, 16.0 if i % 5 < 2 else -10.0, M - pd.Timedelta(days=i), Cote=2.6,
                           **{"Prédiction": 2.5, "Marge attendue": 0.4}) for i in range(100)])
    p = points(preparer(t), pd.DataFrame(), M, bankroll=5000)
    assert _titres(p, AGIR) == [] and _titres(p, SURVEILLER) == []


def test_des_cotes_vieilles_ne_comptent_que_s_il_y_a_des_matchs():
    """Pendant la treve, des cotes de la veille sont normales."""
    vieilles = M - pd.Timedelta(hours=9)
    vide = preparer(pd.DataFrame())
    assert not _titres(points(vide, pd.DataFrame(), M, maj_cotes=vieilles), AGIR)
    p = points(vide, pd.DataFrame(), M, maj_cotes=vieilles, matchs_proches=4)
    assert _titres(p, AGIR) == ["Les cotes ne se mettent plus à jour"]


def test_les_plus_urgents_d_abord():
    p = points(preparer(pd.DataFrame()), _en_cours(30), M, sans_marche=2)
    assert [x.niveau for x in p] == sorted([x.niveau for x in p],
                                           key=[AGIR, SURVEILLER, OK].index)


@pytest.mark.parametrize("ecart,attendu", [
    ("25min", "dans 25 min"), ("3h", "15:00"), ("-2h", "depuis 10:00"),
    ("20h", "demain 08:00"), ("-20h", "hier 16:00"), ("72h", "13 mai 12:00")])
def test_quand(ecart, attendu):
    assert quand(M + pd.Timedelta(ecart), M) == attendu


def test_une_heure_inconnue_ne_passe_pas_pour_un_match_commence():
    assert quand(None, M) == "heure inconnue"
    assert moment(None, M) == "Heure inconnue"
    assert moment(M - pd.Timedelta("1min"), M) == "Commencés"


# ── L'avantage d'un lay ───────────────────────────────────────────────


def test_l_avantage_du_lay_est_celui_du_robot():
    """Meme formule que `ev_lay_liab` (TeNNetPy) : par euro RISQUE, contre la
    cote juste de l'adversaire. Verifie a la main : on laye a 3.00 un joueur
    dont l'adversaire vaut 1.40. Il gagne 1 - 1/1.40 = 28,57 % du temps ; on
    risque 2 pour 1. (0,7143 x 0,97 - 0,2857 x 2) / 2 = +6,07 %."""
    assert avantage_du_lay(3.0, 1.40) == pytest.approx(6.07, abs=0.01)
    assert avantage_du_lay(3.0, 1.50) == pytest.approx(-1.0, abs=0.01)
    for prix, juste in ((None, 1.4), (1.0, 1.4), (3.0, None), (3.0, 1.0)):
        assert avantage_du_lay(prix, juste) is None


# ── Les filtres ───────────────────────────────────────────────────────


def _d():
    return preparer(pd.DataFrame([
        pari(1, quand="2026-05-09", Surface="Gazon", Cote=1.5),
        pari(2, quand="2026-05-02", Surface="Dur", Cote=2.5),
        pari(3, quand="2026-03-01", Surface="Dur", Cote=4.0, **{"Prédiction": None})]))


def test_sans_filtre_tout_reste_meme_un_pari_sans_prediction():
    d, mots = appliquer(_d(), M)
    assert len(d) == 3 and mots == []


def test_une_borne_d_avantage_ecarte_les_paris_sans_prediction():
    assert list(appliquer(_d(), M, av_min=-99.0)[0]["ID_MATCH"]) == ["m2", "m1"]


def test_sept_jours_comptent_aujourd_hui():
    assert len(appliquer(_d(), M, periode=7)[0]) == 1
    assert len(appliquer(_d(), M, periode=9)[0]) == 2


def test_les_filtres_s_additionnent_et_se_nomment():
    d, mots = appliquer(_d(), M, listes={"Surface": ["Dur"]}, cote_max=3.0)
    assert list(d["ID_MATCH"]) == ["m2"]
    assert mots == ["Dur", "cote jusqu'à 3.00"]
