"""Les calculs du site, chacun contre une verite connue d'avance."""

import math

import numpy as np
import pandas as pd
import pytest

from affichage import argent, nombre, pourcent
from apparence import court
from apparence import graphiques
from apparence.composants import avantage, forme, rouleau, tableau_de_score
from calculs import (
    MATCHS_MIN, bande_du_hasard, creux, etiquette, fiabilite, jour_de_saison, joueurs,
    lecture_du_hasard, notes_du_modele, par_jour, par_mois, par_semaine, pour_le_modele,
    preparer, projection, ruban_des_surfaces, segments, suites, synthese,
)
from outils import pari


def _paris(n=400, p=0.5, cote=2.0, juste=2.0, graine=0, **autres):
    rng = np.random.default_rng(graine)
    jours = pd.date_range("2026-01-05", periods=n, freq="12h")
    return pd.DataFrame([
        pari(i, 10 * (cote - 1) if rng.random() < p else -10.0, jours[i], Cote=cote,
             **{"Prédiction": juste, "Marge attendue": 10 * (cote / juste - 1)}, **autres)
        for i in range(n)])


# ── L'ecriture des nombres ────────────────────────────────────────────


@pytest.mark.parametrize("valeur,decimales,signe,attendu", [
    (1234.5, 1, True, "+1\u00a0234,5"), (-1234.5, 1, True, "\u22121\u00a0234,5"),
    (0, 0, True, "0"), (-0.001, 1, True, "0,0"), (None, 0, False, "—"),
    (float("nan"), 0, False, "—"), ("12", 0, False, "12")])
def test_un_nombre_a_la_francaise(valeur, decimales, signe, attendu):
    assert nombre(valeur, decimales, signe) == attendu


def test_l_unite_se_choisit_a_un_seul_endroit():
    assert argent(12.34, 2, True, unites=False) == "+12,34\u00a0€"
    assert argent(12.34, signe=True, unites=True) == "+12,3\u00a0u"
    assert pourcent(3.456, 1, True) == "+3,5\u00a0%"


# ── Le tableau de depart ──────────────────────────────────────────────


def test_en_unites_on_divise_AVANT_de_sommer():
    """Deux paris a 2.00, un gros perdu, un petit gagne : en euros on perd, en
    unites on est a zero."""
    t = pd.DataFrame([pari(1, -100.0, Mise=100.0), pari(2, 10.0, Mise=10.0)])
    assert synthese(preparer(t))["gain"] == -90
    s = synthese(preparer(t, unites=True))
    assert (s["gain"], s["mise"], s["paris"]) == (0.0, 2.0, 2)


def test_a_heure_egale_l_ordre_de_la_base_reste():
    """Le point clique sur la courbe ouvre la ligne de meme rang : un tri
    instable ouvrirait le match du voisin."""
    t = pd.DataFrame([pari(i, quand="2026-05-01 12:00") for i in range(30)])
    assert list(preparer(t)["ID_MATCH"]) == [f"m{i}" for i in range(30)]


def test_un_tableau_vide_reste_utilisable_partout():
    d = preparer(pd.DataFrame())
    assert synthese(d)["roi"] is None
    assert creux(d) is None and lecture_du_hasard(d) is None
    for f in (par_jour, par_semaine, par_mois, suites, joueurs, bande_du_hasard):
        assert f(d).empty
    assert ruban_des_surfaces(d) == [] and segments(d, "Surface").empty


# ── La part du hasard ─────────────────────────────────────────────────


def test_la_bande_du_hasard_est_celle_d_un_tirage():
    """Contre une simulation : 300 paris, la vraie probabilite du modele."""
    d = preparer(_paris(300, cote=2.6, juste=2.4))
    b = bande_du_hasard(d)
    rng = np.random.default_rng(3)
    gagne = rng.random((6000, 300)) < 1 / 2.4
    totaux = np.where(gagne, 16.0, -10.0).sum(1)
    demi = (b["haut"].iloc[-1] - b["bas"].iloc[-1]) / 2
    assert demi == pytest.approx(1.6449 * totaux.std(), rel=0.04)
    dedans = ((totaux > b["bas"].iloc[-1]) & (totaux < b["haut"].iloc[-1])).mean()
    assert dedans == pytest.approx(0.90, abs=0.02)


def test_un_match_parie_des_DEUX_cotes_ne_compte_pas_deux_fois():
    """Miser autant sur chacun a 2.00 annule tout risque : quelle que soit
    l'issue, on recupere la meme somme."""
    a = pari(1, 10.0, player_bet="A", Match="A - B")
    b = pari(1, -10.0, player_bet="B", Match="A - B")
    d = preparer(pd.DataFrame([a, b]))
    bande = bande_du_hasard(d)
    assert bande["haut"].iloc[-1] - bande["bas"].iloc[-1] == pytest.approx(0)


def test_la_lecture_distingue_malchance_et_erreur():
    # Exactement un pari gagne sur deux, comme annonce.
    juste = _paris(400, cote=2.1, juste=2.0)
    juste["Gains net"] = [11.0, -10.0] * 200
    juste = preparer(juste)
    assert lecture_du_hasard(juste)["etat"] == "normal"
    # Le modele annonce une chance sur deux ; il n'y en a qu'une sur trois.
    faux = lecture_du_hasard(preparer(_paris(400, p=0.33, cote=2.1, juste=2.0)))
    assert faux["etat"] == "bas" and faux["chances"] < 0.001
    assert "trop optimiste" in faux["phrase"]


def test_trop_peu_de_matchs_ne_se_lit_pas():
    assert lecture_du_hasard(preparer(_paris(MATCHS_MIN - 1))) is None
    assert lecture_du_hasard(preparer(_paris(MATCHS_MIN))) is not None


# ── Les decoupages ────────────────────────────────────────────────────


def test_le_hasard_pur_ne_sort_presque_jamais_du_lot():
    """La raison d'etre de la vue : 60 groupes sans AUCUN avantage. L'ancien
    panneau en aurait nomme trois « points forts ». Neuf sur dix restent gris."""
    verdicts = []
    for g in range(60):
        d = preparer(_paris(120, p=0.5, cote=2.0, graine=g))
        verdicts.append(segments(d, "Surface", tirages=400)["verdict"].iloc[0])
    assert sum(v != "hasard" for v in verdicts) <= 12, verdicts


def test_un_vrai_avantage_se_voit():
    d = preparer(_paris(400, p=0.62, cote=2.0))
    s = segments(d, "Surface").iloc[0]
    assert s["verdict"] == "gagnant" and s["bas"] > 0


def test_sous_trente_matchs_aucune_fourchette():
    s = segments(preparer(_paris(MATCHS_MIN - 1)), "Surface").iloc[0]
    assert s["verdict"] == "trop peu" and math.isnan(s["bas"])


def test_la_fourchette_se_calcule_par_MATCH():
    """Le meme match parie dix fois n'est pas dix preuves : la fourchette
    doit rester aussi large qu'avec un seul pari par match."""
    un = _paris(60, p=0.5)
    dix = pd.concat([un.assign(player_bet=lambda t, k=k: t["player_bet"] + str(k))
                     for k in range(10)])
    a = segments(preparer(un), "Surface").iloc[0]
    b = segments(preparer(dix), "Surface").iloc[0]
    assert b["paris"] == 600 and b["matchs"] == 60
    assert (b["haut"] - b["bas"]) == pytest.approx(a["haut"] - a["bas"], rel=0.02)


def test_les_tranches_se_lisent_dans_leur_ordre():
    t = pd.DataFrame([pari(i, Cote=c) for i, c in enumerate((6.0, 1.2, 2.2, 1.5, 3.0))])
    assert list(segments(preparer(t), "Cote")["categorie"]) == [
        "moins de 1.50", "1.50 à 2.00", "2.00 à 2.50", "3.00 à 5.00", "5.00 et plus"]


def test_le_circuit_n_est_dit_qu_une_fois():
    t = preparer(pd.DataFrame([
        pari(1, **{"Type de tournoi": "Atp - ATP 250/500"}),
        pari(2, **{"Type de tournoi": "Atp - Challenger"}),
        pari(3, **{"Type de tournoi": "Doubles - WTA 250"})]))
    assert list(etiquette(t, "Niveau")) == ["ATP 250/500", "ATP, Challenger",
                                            "Doubles, WTA 250"]


# ── Le temps ──────────────────────────────────────────────────────────


def test_une_semaine_sans_pari_se_voit():
    t = pd.DataFrame([pari(1, quand="2026-01-06"), pari(2, quand="2026-01-28")])
    s = par_semaine(preparer(t))
    assert list(s["paris"]) == [1, 0, 0, 1]
    assert all(x.weekday() == 0 for x in s["semaine"])


def test_la_saison_part_du_1er_janvier_meme_ouverte_en_decembre():
    q = pd.Series(pd.to_datetime(["2026-12-31 12:00", "2027-01-01 00:00"]))
    assert list(jour_de_saison(q, "2027")) == [-0.5, 0.0]


def test_le_ruban_suit_la_surface_qui_domine():
    t = [pari(i, quand="2026-04-01", Surface="Dur") for i in range(3)]
    t += [pari(10 + i, quand="2026-04-15", Surface="Terre battue") for i in range(3)]
    t += [pari(20, quand="2026-04-15 20:00", Surface="Dur")]
    t += [pari(30, quand="2026-04-22", Surface="Terre battue")]
    r = ruban_des_surfaces(preparer(pd.DataFrame(t)))
    assert [(m["surface"], m["i0"], m["i1"]) for m in r] == [
        ("Dur", 0, 2), ("Terre battue", 3, 7)]


# ── Le risque ─────────────────────────────────────────────────────────


def _suite(*gains):
    jours = pd.date_range("2026-03-01", periods=len(gains), freq="D")
    return preparer(pd.DataFrame([pari(i, g, jours[i]) for i, g in enumerate(gains)]))


def test_la_pire_baisse_et_son_retour():
    c = creux(_suite(50, -20, -40, 10, 60, -5))
    assert (c["pire"], c["actuel"]) == (-60, -5)
    assert (c["debut"].day, c["fond"].day, c["retour"].day) == (1, 3, 5)


def test_une_saison_qui_commence_par_perdre_est_DEJA_en_baisse():
    c = creux(_suite(-30, 10))
    assert (c["pire"], c["actuel"], c["retour"]) == (-30, -20, None)


def test_les_suites():
    t = suites(_suite(1, 1, -1, -1, -1, 1))
    assert list(zip(t["gagnee"], t["longueur"])) == [(True, 2), (False, 3), (True, 1)]


def test_la_projection_suit_l_esperance_et_respecte_les_bornes():
    d = preparer(_paris(400, p=0.6, cote=2.0))
    roi = d["Gains net"].sum() / d["Mise"].sum()
    r = projection(d, 1000, "fixe", 1.0, 3000, 200)
    attendu = 1000 * (1 + 0.01 * roi) ** 200
    assert r["trajets"][:, -1].mean() == pytest.approx(attendu, rel=0.02)
    # Mise plafonnee a un euro : on ne peut pas bouger de plus de 50 en 50 paris.
    borne = projection(d, 1000, "fixe", 5.0, 200, 50, plafond=1.0)
    assert np.abs(borne["trajets"][:, -1] - 1000).max() <= 50
    # On ne mise jamais plus que ce qui reste.
    assert projection(d, 5, "fixe", 1.0, 200, 300, plancher=7.0)["trajets"].min() >= 0


# ── Le modele ─────────────────────────────────────────────────────────


def test_un_modele_juste_est_dit_juste_et_un_modele_optimiste_non():
    n = notes_du_modele(pour_le_modele(preparer(_paris(1500, p=0.5, cote=2.1, juste=2.0))))
    assert n["annonce_juste"]
    n = notes_du_modele(pour_le_modele(preparer(_paris(1500, p=0.4, cote=2.1, juste=2.0))))
    assert not n["annonce_juste"] and n["observe"] < n["annonce"]


def test_a_egalite_on_ne_designe_pas_de_vainqueur():
    """Modele et marche identiques : l'ancien affichage disait « le marche
    fait mieux » pour un ecart a la dixieme decimale."""
    n = notes_du_modele(pour_le_modele(preparer(_paris(300, cote=2.0, juste=2.0))))
    assert n["contre_marche"] == "egal"


def test_la_fiabilite_couvre_la_verite():
    rng = np.random.default_rng(5)
    p = rng.uniform(0.2, 0.8, 3000)
    t = pd.DataFrame({"p_modele": p, "gagne": (rng.random(3000) < p).astype(int)})
    f = fiabilite(t, 8)
    dedans = ((f["bas"] <= f["annonce"]) & (f["annonce"] <= f["haut"])).sum()
    assert len(f) == 8 and dedans >= 6


def test_les_joueurs_du_plus_joue_au_moins_joue():
    t = pd.DataFrame([pari(i, player_bet="Souvent") for i in range(3)]
                     + [pari(9, -10.0, player_bet="Une fois")])
    j = joueurs(preparer(t))
    assert list(j["joueur"]) == ["Souvent", "Une fois"]
    assert list(j["roi"]) == [100.0, -100.0]


# ── Le film de la saison ──────────────────────────────────────────────


def test_le_film_raconte_la_MEME_saison_que_la_courbe():
    t = pd.DataFrame([pari(1, 10.0, "2026-04-01 10:00"), pari(2, -4.0, "2026-04-01 18:00"),
                      pari(3, 5.0, "2026-06-10", Surface="Gazon")])
    f = court.donnees_du_film(preparer(t), "Saison 2026", unites=False)
    assert [(j["d"], j["c"], j["n"], j["s"]) for j in f["jours"]] == [
        ("1 avr.", 6.0, 2, "Dur"), ("10 juin", 11.0, 3, "Gazon")]
    assert f["jours"][-1]["r"] == pytest.approx(11 / 30 * 100, abs=0.01)
    assert f["suffixe"] == "\u00a0€" and "+11" in f["resume"]
    u = court.donnees_du_film(preparer(t, unites=True), "Saison 2026", unites=True)
    assert "€" not in court.page(u), "le film suit l'unite, donc le mode presentation"


def test_une_donnee_ne_peut_pas_sortir_du_script():
    """Un nom de surface vient de la base : « </script> » y fermerait la page."""
    vu = court.page({"mode": "film", "jours": [{"s": "</script><img src=x>"}]})
    assert "</script><img" not in vu and vu.count("</script>") == 1


def test_le_chiffre_qui_roule_se_lit_d_un_bloc():
    vu = rouleau("+1\u00a0234,5\u00a0u")
    assert "<span class='tn-lu'>+1\u00a0234,5\u00a0u</span>" in vu
    assert "aria-hidden='true'" in vu and vu.count("class='case'") == 5


# ── Le tableau de score et la barre d'avantage ────────────────────────


def test_le_score_se_lit_comme_au_bord_du_court():
    vu = tableau_de_score("Dravik R. - Mirasco N.", "6-4 4-6 7-6(5)", "Mirasco N.")
    haut, bas = vu.split("Mirasco N.")
    assert haut.count("<i class='set'>") == 2 and bas.count("<i class='set'>") == 1
    assert "choisi" in haut.split("Dravik R.")[1], "la balle est devant NOTRE joueur"


@pytest.mark.parametrize("score", ["6-4 2-1 ab.", "w.o.", "6-4, ?"])
def test_un_score_qu_on_ne_sait_pas_lire_s_ecrit_tel_quel(score):
    """Le ranger de travers dirait un resultat faux."""
    vu = tableau_de_score("A - B", score, "A")
    assert score in vu and "<i " not in vu


def test_la_barre_d_avantage_plafonne_et_garde_son_chiffre():
    assert "width:100%" in avantage(55.0) and "+55,0" in avantage(55.0)
    assert "class='sous'" in avantage(-3.0) and "−3,0" in avantage(-3.0)
    assert avantage(None) == "" == avantage(float("nan"))


def test_la_forme_montre_les_derniers_paris_dans_l_ordre():
    t = preparer(pd.DataFrame([pari(1, 10.0, "2026-04-01"), pari(2, -4.0, "2026-04-02")]))
    vu = forme(t)
    assert vu.index("class='haut'") < vu.index("class='sous'")
    assert "1 gagnés sur les 2" in vu


def test_les_graduations_sont_rondes_et_comprennent_zero():
    assert graphiques._graduations(-53.0, 1194.0) == [0, 500, 1000]
    assert 0 in graphiques._graduations(-3.2, 1.1)
