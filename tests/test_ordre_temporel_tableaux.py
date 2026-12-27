"""La regle d'affichage : tout tableau a axe TEMPOREL se lit du plus recent
au plus ancien.

Ce module tient les tableaux des pages heritees -- « Système », « Matchs a
venir », et l'historique des paris. Ceux des pages du PoC
(bilan de collecte, liste des matchs, point par point, recit des jeux) sont
tenus la ou ils vivent, dans `test_bilan_collecte.py` et
`test_pages_match.py`.

LE PIEGE QUE CES TESTS EXISTENT POUR ATTRAPER : ces pages affichent leurs
dates en `jj/mm/aaaa`, un TEXTE. Trier ce texte donne un ordre
alphabetique -- « 30/07/2026 » y passe AVANT « 05/08/2026 ». Les quatre
rencontres reelles de `MATCHS_REELS_A_VENIR` ont ete choisies pour que les
deux ordres soient presque opposes : un tri sur le texte est donc FATAL au
test, la ou quatre dates du meme mois l'auraient laisse passer.

Les tableaux se relisent depuis le rendu REEL de la page (`AppTest`), pas
depuis une fonction rejouee : ce qui compte est ce que voit l'utilisateur.
"""

import pandas as pd
import pytest

from calculs import preparer, segments
from fixtures_reelles import MATCHS_REELS_A_VENIR
from outils import ouvrir, pari
from vues.historique import regrouper

#: L'ordre du TEMPS decroissant sur les quatre rencontres reelles. Ecrit une
#: fois, en toutes lettres, pour que l'attente soit lisible sans recalcul.
ATTENDU_DECROISSANT = [
    "Luciano",   # Darderi,   2026-08-05 00:30
    "Rafael",    # Jodar,     2026-08-02 00:00
    "Denis",     # Yevseyev,  2026-07-30 08:00
    "Frances",   # Tiafoe,    2026-07-28 00:00
]

#: Ce que rendrait un tri sur le TEXTE « jj/mm/aaaa ». Aucun test ne doit
#: jamais l'obtenir -- il est ici pour que l'echec le nomme.
ORDRE_DU_TEXTE = ["Denis", "Frances", "Luciano", "Rafael"]  # 30/07 28/07 05/08 02/08


def _melangees():
    """Les quatre rencontres REELLES, dans un ordre qui n'est ni celui du
    temps ni celui du texte.

    Une entree deja triee laisserait passer une page qui recopie son entree
    sans rien trier -- exactement l'etat de `alerts.py` avant ce tour, ou la
    requete elle-meme n'a aucun `ORDER BY` (trois `SELECT` en `UNION ALL`).
    """
    return pd.DataFrame([MATCHS_REELS_A_VENIR[i] for i in (2, 0, 3, 1)])


def _premier_mot(valeurs):
    """Le prenom du premier joueur de chaque libelle « A B - C D »."""
    return [str(v).split()[0] for v in valeurs]


# ══════════════════════════════════════════════════════════════════════
# Page « Alertes » : les matchs de l'heure absents de `betfair_links`
# ══════════════════════════════════════════════════════════════════════


def _page_alertes(monkeypatch, manquants):
    import data

    monkeypatch.setattr(
        data, "load_future_matchs_missing_betfair",
        lambda within_minutes=60: manquants)
    monkeypatch.setattr(data, "load_future_matchs", lambda: pd.DataFrame())
    monkeypatch.setattr(data, "load_odds_latest_maj_time", lambda: None)
    monkeypatch.setattr(
        data, "prepare_bets_data",
        lambda uid, finished=True: pd.DataFrame())
    return ouvrir("ecrans/systeme.py", "sante")


def _tableau_betfair(at):
    """Le tableau des matchs sans marche, reconnu par ses colonnes."""
    for d in at.dataframe:
        if {"Date", "Match", "Identifiant"} <= set(d.value.columns):
            return d.value
    return None


def test_alertes_les_matchs_sans_lien_betfair_sont_du_plus_recent_au_plus_ancien(
        monkeypatch):
    """Ce tableau n'avait AUCUN tri : la requete est un `UNION ALL` de trois
    `SELECT` sans `ORDER BY`, donc l'ordre affiche etait celui que la base
    voulait bien rendre.

    La colonne « Date » reste une DATE, mise en forme par le navigateur :
    trier du texte `jj/mm` donnerait l'ordre alphabetique, que ce test nomme.
    """
    at = _page_alertes(monkeypatch, _melangees())
    table = _tableau_betfair(at)
    assert table is not None, "tableau des matchs sans lien Betfair introuvable"

    assert _premier_mot(table["Match"]) == ATTENDU_DECROISSANT, \
        table.to_dict("records")
    assert _premier_mot(table["Match"]) != ORDRE_DU_TEXTE, \
        "le tri porte sur le TEXTE de la date, pas sur la date"
    # La date AFFICHEE reste celle de sa ligne : trier une colonne seule les
    # decorrelerait, et chaque match porterait la date d'un autre.
    assert [f"{d:%d/%m/%Y %H:%M}" for d in table["Date"]] == [
        "05/08/2026 00:30", "02/08/2026 00:00",
        "30/07/2026 08:00", "28/07/2026 00:00"], table.to_dict("records")


def test_alertes_un_match_SANS_DATE_ne_prend_pas_la_tete(monkeypatch):
    """Une date absente ne peut pas passer pour la plus recente -- ni faire
    lever la page. Elle part en fin de tableau."""
    sans_date = dict(MATCHS_REELS_A_VENIR[0])
    sans_date.update({"tourney_date": None, "ID_MATCH": "SANSDATE",
                      "winner_name": "Zzz Inconnu"})
    at = _page_alertes(
        monkeypatch, pd.DataFrame([sans_date] + MATCHS_REELS_A_VENIR))
    table = _tableau_betfair(at)
    assert table is not None
    assert _premier_mot(table["Match"])[0] == "Luciano", \
        table.to_dict("records")
    assert _premier_mot(table["Match"])[-1] == "Zzz", table.to_dict("records")


# ══════════════════════════════════════════════════════════════════════
# Page « Matchs a venir » : le tableau detaille
# ══════════════════════════════════════════════════════════════════════
#
# Les colonnes de prediction et de cote sont RONDES et identiques d'une ligne
# a l'autre : ce tableau-ci ne se juge que sur son ordre, et des montants
# inventes ligne a ligne feraient croire a une mesure. Le depot est public --
# aucune valeur de pari, de prediction reelle ou de compte n'y entre (meme
# regle que `fixtures_bets_synthetiques.py`).


def _page_a_venir(monkeypatch, matchs, mode):
    import data

    enrichis = matchs.copy()
    enrichis["winner_pred"] = 1.5
    enrichis["loser_pred"] = 3.0
    enrichis["max_odds1"] = 2.0
    enrichis["max_odds2"] = 2.0
    enrichis["surface"] = "Hard"
    enrichis["round"] = "R32"
    enrichis["odds_lien"] = ""

    monkeypatch.setattr(data, "load_future_matchs", lambda: enrichis)
    return ouvrir("ecrans/paris.py", "a-venir", pref_av_quoi="Tous les matchs",
                  pref_av_mode=mode)


def _tableau_detaille(at):
    for d in at.dataframe:
        if {"Date", "Match", "Avantage 1"} <= set(d.value.columns):
            return d.value
    return None


def test_a_venir_le_tableau_detaille_est_du_plus_recent_au_plus_ancien(
        monkeypatch):
    """Le tableau detaille est un tableau DATE : il se lit du plus recent au
    plus ancien, et c'est LUI qui pose cet ordre.

    Le tri n'a volontairement pas ete mis dans `a_venir.preparer`, dont la
    sortie sert AUSSI aux cartes -- meme si celles-ci se retrient elles-memes
    (test suivant). Deux lectures de la meme donnee, deux ordres : les
    separer est ce qui permet a chacune de dire le sien.
    """
    at = _page_a_venir(monkeypatch, _melangees(), "Tableau")
    table = _tableau_detaille(at)
    assert table is not None, "tableau detaille introuvable"

    assert _premier_mot(table["Match"]) == ATTENDU_DECROISSANT, \
        table.to_dict("records")
    assert list(table["Date"]) == sorted(table["Date"], reverse=True), \
        table.to_dict("records")
    # L'heure suit la date : « 00:30 » du 5 aout en tete, pas « 08:00 » du
    # 30 juillet -- un tri sur la seule heure les inverserait.
    assert f"{table['Date'].iloc[0]:%H:%M}" == "00:30", table.to_dict("records")


def test_a_venir_les_CARTES_restent_chronologiques(monkeypatch):
    """La contrepartie du test precedent, et l'exception ASSUMEE.

    Les cartes ne sont pas un tableau : ce sont des tuiles groupees par
    TOURNOI, et chaque tournoi est place a l'heure de son premier match. Cet
    ordre croissant est ce qui fait qu'un tournoi ne s'annonce qu'une fois --
    exactement la raison pour laquelle `live_data.ordonner_par_tournoi` fait
    de meme sur la page « En direct ». Un operateur qui prepare sa journee
    lit d'ailleurs ces tuiles dans l'ordre ou les matchs vont se jouer.

    On le lit sur l'ordre des ENTETES de tournoi : Citi Open (28/07, son
    premier match) avant Samsun (30/07) avant Montreal (05/08).
    """
    at = _page_a_venir(monkeypatch, _melangees(), "Cartes")
    entetes = [str(m.value) for m in at.markdown if str(m.value).startswith("####")]
    tournois = [t for t in entetes
                if any(n in t for n in ("Citi Open", "Samsun", "Montreal"))]
    assert len(tournois) == 3, entetes
    assert "Citi Open" in tournois[0], tournois
    assert "Samsun" in tournois[1], tournois
    assert "Montreal" in tournois[2], tournois


# ══════════════════════════════════════════════════════════════════════
# Historique : les paris, un par un ou regroupes dans le temps
# ══════════════════════════════════════════════════════════════════════
#
# Les paris sont SYNTHETIQUES en valeur (depot public). Les gains DECROISSENT
# quand les dates croissent : un tri par gains rendrait exactement l'ordre
# inverse de celui qu'on attend, et ne passerait donc pas pour un tri par date.

_PARIS = pd.DataFrame([
    pari(1, 500.0, "2026-07-28 10:00", Match="Aa Un - Bb Deux", player_bet="Aa Un"),
    pari(2, 200.0, "2026-07-30 11:00", Match="Cc Trois - Dd Quatre", player_bet="Cc Trois"),
    pari(3, 1.0, "2026-08-05 12:00", Match="Ee Cinq - Ff Six", player_bet="Ee Cinq"),
])


@pytest.mark.parametrize("par,attendu", [
    ("Jour", ["Mercredi 5 août", "Jeudi 30 juillet", "Mardi 28 juillet"]),
    ("Semaine", ["3 août au 9 août", "27 juil. au 2 août"]),
    ("Mois", ["Août", "Juillet"]),
])
def test_l_historique_groupe_est_du_plus_recent_au_plus_ancien(par, attendu):
    """Les libelles sont du TEXTE : « Mercredi 5 aout » ne se trie pas. C'est
    la date, avant la mise en forme, qui porte l'ordre."""
    t = regrouper(preparer(_PARIS), par)
    assert list(t[par]) == attendu, t.to_dict("records")
    assert t["Paris"].sum() == 3 and t["Gains"].sum() == 701


def test_deux_annees_melangees_se_nomment():
    deux = pd.concat([_PARIS, _PARIS.assign(Date=pd.Timestamp("2025-08-05"))])
    t = regrouper(preparer(deux), "Mois")
    assert list(t["Mois"]) == ["Août 2026", "Juillet 2026", "Août 2025"]


def test_l_historique_pari_par_pari_est_du_plus_recent_au_plus_ancien(monkeypatch):
    import data

    monkeypatch.setattr(data, "prepare_bets_data", lambda uid, finished=True: _PARIS)
    at = ouvrir("ecrans/paris.py", "historique")
    t = next(d.value for d in at.dataframe if "Pari sur" in d.value.columns)
    assert _premier_mot(t["Match"]) == ["Ee", "Cc", "Aa"], t.to_dict("records")


def test_les_jours_de_la_semaine_restent_du_lundi_au_dimanche():
    """La contre-epreuve : un jour de la semaine n'est PAS une date, c'est un
    cycle. L'exception est voulue, pas oubliee."""
    s = segments(preparer(_PARIS), "Jour de la semaine")
    assert list(s["categorie"]) == ["Mardi", "Mercredi", "Jeudi"]
