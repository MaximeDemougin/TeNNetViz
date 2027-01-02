"""Les ordres en attente, relus dans le journal du robot. Les lignes sont de vraies lignes."""

import re

from web.serveur import ordres as o

POSE = """07:57:29 - 🎾 [ve4NU8eD] Gojo B vs Virtanen O | Δt=-2m
07:57:29 -   H Gojo B @2.34 b=2.34 l=2.36 pred=1.69 v=1.020 liab=94 max=2.34 → 🏠 🆕 Lay @2.34 l=94.1
07:57:29 - API place_bet OK — market=1.267484394 sel=10760646 @2.34 size=70.23 side=LAY
"""


def jouer(t):
    l = t.splitlines()
    assert all(re.search(o.MOTIF, x) for x in l if x.strip()), "le tri du serveur laisserait passer a cote"
    return o.rejouer(l)


def test_un_ordre_pose_attend():
    (x,), _ = jouer(POSE)
    assert (x["joueur"], x["adverse"], x["prix"], x["reste"], x["pose"]) == ("Gojo B", "Virtanen O", 2.34, 70.23, "07:57")


def test_pris_en_entier_il_n_attend_plus():
    ouverts, d = jouer(POSE + "07:58:25 - 💾 Bet INSERT — ref=237466132 ID_MATCH=ve4NU8eD bet=0 (Borna Gojo) lay @2.34 stake=94.11 liab=94.11")
    assert ouverts == [] and (d["comment"], d["fin"], d["joueur"]) == ("pris", "07:58", "Gojo B")


def test_pris_en_partie_la_base_dit_la_SUITE():
    (x,), _ = jouer(POSE + "07:58:25 - 💾 Bet INSERT — ref=9 ID_MATCH=ve4NU8eD bet=0 (Borna Gojo) lay @2.34 stake=13.40 liab=13.40")
    assert x["ref"] == "9" and round(x["reste"], 2) == 60.23
    assert round(o.prendre(x, 30.0)["reste"], 2) == 40.23 and o.prendre(x, 70.23) is None


def test_retire_par_le_robot():
    ouverts, d = jouer(POSE + "07:59:19 - Canceling bet 237466007: No value on home lay - ID_MATCH: ve4NU8eD, Player: Gojo B, Market: 1.267484394\n07:59:20 - API cancel_bet OK — offer=237466007")
    assert ouverts == [] and d["comment"] == "retiré"
    ouverts, _ = jouer(POSE + "07:59:19 - Canceling bet 5: Market 1.267484394 not in active markets (no longer eligible for betting), ID_MATCH: nan\n07:59:20 - API cancel_bet OK — offer=5")
    assert ouverts == []


def test_annuler_UN_ordre_ne_touche_pas_les_autres():
    autre = POSE.replace("ve4NU8eD", "AUTRE000").replace("1.267484394", "1.5")
    (x,), _ = jouer(POSE + autre + "07:59:19 - Canceling bet 7: No value on home lay - ID_MATCH: AUTRE000, Player: x\n07:59:20 - API cancel_bet OK — offer=7")
    assert x["match"] == "ve4NU8eD"


def test_deplace_puis_corrige_par_ORBITX():
    (x,), _ = jouer(POSE + "07:58:02 - 🔄 Update ve4NU8eD H | 2.34→2.36 s=70.2→69.10 l=94.1 | v=+6%\n07:58:03 - API edit_bet OK — offer=237466132 @2.36 size=69.1")
    assert (x["prix"], x["reste"], x["pose"]) == (2.36, 69.1, "07:57")
    (x,), _ = jouer(POSE + "07:58:10 - 📋 Gojo B [ve4NU8eD] | H: liab=60.0 matché=-34 en_cours=44.8@2.34")
    assert x["reste"] == 44.8


def test_le_match_commence_ou_le_robot_n_a_plus_rien():
    for fin in ("02/01/2027 07:58:25 - 🏁 market 1.267484394 went inPlay → moved aside (no more refresh; 3 active subs left)",
                "02/01/2027 08:10:00 - 😴 #1 Pas de matchs à jouer — pause 5min"):
        ouverts, d = jouer(POSE + fin)
        assert ouverts == [] and d["comment"] == "match commencé"
