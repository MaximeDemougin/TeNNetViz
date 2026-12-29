"""Un match raconte : jamais les points de l'un chez l'autre, jamais un point invente."""

import json
import os
import sys
from pathlib import Path

os.environ["TENNETVIZ_DEMO"] = "1"
import web.serveur  # noqa: E402,F401
import pandas as pd  # noqa: E402
import pytest  # noqa: E402

from demo import base  # noqa: E402
from web.serveur import match as m  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tests"))


def releves(*lignes, sert=None):
    """« 0-1 15-30 » : un score, des points ; `sert` alterne a chaque jeu."""
    out = []
    for i, x in enumerate(lignes):
        score, points = x.split(" ")
        jeux = sum(sum(s) for s in m._sets(score))
        out.append({"event_id": "1", "recv_ts": i, "score": score, "points": points,
                    "indicator": None if sert is None else ("1,0", "0,1")[(sert + jeux) % 2]})
    return pd.DataFrame(out)


def test_un_jeu_point_par_point():
    r = m.recit(releves("0-0 0-0", "0-0 15-0", "0-0 15-15", "0-0 30-15", "0-0 40-15", "1-0 0-0", "1-0 0-15"))
    j = r["jeux"][0]
    assert j["points"] == [0, 1, 0, 0, 0] and j["qui"] == 0 and j["avant"] == [0, 0]


def test_egalite_et_avantages():
    r = m.recit(releves("0-0 40-40", "0-0 A-40", "0-0 40-40", "0-0 40-A", "0-0 40-40", "0-0 40-A", "0-1 0-0"))
    assert r["jeux"][0]["points"][-6:] == [0, 1, 1, 0, 1, 1] and r["jeux"][0]["qui"] == 1


def test_jeu_decisif_et_ses_chiffres():
    r = m.recit(releves("6-6 0-0", "6-6 0-1", "6-6 0-2", "6-6 1-2", "7-6,0-0 0-0"), officiel=[(7, 6), (6, 0)])
    # Commence a 6-6 : douze jeux manquent sur treize, ce n'est plus un recit.
    assert r is None
    lignes = [f"{a}-{b} 0-0" for a, b in [(i // 2 + i % 2, i // 2) for i in range(12)]]
    r = m.recit(releves(*lignes, "6-6 0-0", "6-6 0-1", "6-6 0-2", "6-6 1-2", "6-7,0-0 0-0"))
    j = r["jeux"][-1] if r["jeux"][-1]["decisif"] else r["jeux"][-2]
    assert j["decisif"] and j["points"] == [1, 1, 0, 1] and j["qui"] == 1 and not j["break"] and j["sert"] is None


def test_ce_que_le_direct_a_manque_MANQUE():
    # De 0-0 a 30-0 : deux points au premier. De 15-0 a 30-15 : un chacun, dans un ordre inconnu.
    r = m.recit(releves("0-0 30-0", "1-0 15-0", "1-0 30-15", "2-0 0-0", "2-1 0-0"))
    assert r["jeux"][0]["points"] == [0, 0, 0] and r["jeux"][1]["points"] == [0, None, None, 0]
    # Deux jeux passes sans releve : on ne dit pas qui les a gagnes.
    r = m.recit(releves("0-0 0-0", "1-0 0-0", "2-0 0-0", "2-1 0-0", "3-2 0-0", "4-2 0-0", "5-2 0-0"))
    trou = next(j for j in r["jeux"] if j["avant"] == [2, 1])
    assert trou["qui"] is None and trou["manque"] == 1 and r["tous"] == r["releves"] + 1
    assert not any(j["break"] for j in r["jeux"]), "sans savoir qui sert, aucun break"


def test_qui_sert_se_verifie_et_se_complete():
    suite = [f"{a}-{b} 0-0" for a, b in ((0, 0), (1, 0), (1, 1), (2, 1), (3, 1), (4, 1), (4, 2))]
    t = releves(*suite, sert=0)
    r = m.recit(t)
    assert [j["sert"] for j in r["jeux"]] == [0, 1, 0, 1, 0, 1, 0]
    assert [j["break"] for j in r["jeux"]][:4] == [False, False, False, True]
    t.loc[2, "indicator"] = None
    assert m.recit(t)["jeux"][2]["sert"] == 0, "un releve muet se deduit des autres"
    t["indicator"] = "1,0"  # toujours le meme : la source se trompe
    r = m.recit(t)
    assert {j["sert"] for j in r["jeux"]} == {None} and not any(j["break"] for j in r["jeux"])


def test_deux_flux_ne_font_pas_reculer():
    t = releves("0-0 15-0", "1-0 0-0", "0-0 30-0", "1-0 15-0", "0-0 40-0", "2-0 0-0", "1-0 40-0", "2-1 0-0")
    assert [j["avant"] for j in m.recit(t)["jeux"]] == [[0, 0], [1, 0], [2, 0], [2, 1]]


def test_le_mauvais_match_ne_s_affiche_pas():
    lignes = [f"{a}-{b} 0-0" for a, b in ((0, 0), (1, 0), (2, 0), (3, 0), (4, 0), (5, 0))] + ["6-0,0-0 0-0", "6-0,1-0 0-0"]
    assert m.recit(releves(*lignes), officiel=[(6, 0), (6, 2)])
    assert m.recit(releves(*lignes), officiel=[(6, 4), (6, 2)]) is None
    # A l'envers, ce serait donner les points de l'un a l'autre.
    assert m.recit(releves(*lignes), inverse=True, officiel=[(6, 0), (6, 2)]) is None
    assert m.recit(releves(*lignes), inverse=True, officiel=[(0, 6), (2, 6)])["jeux"][0]["qui"] == 1


@pytest.mark.parametrize("a, b, p1, p2, attendu", [
    ("Duckworth J.", "O'Connell C.", "James Duckworth", "Christopher O'Connell", False),
    ("Uchijima M.", "Sabalenka A.", "Aryna Sabalenka", "Moyuka Uchijima", True),
    ("Moller E.", "Molleker R.", "Rudolf Molleker", "Elmer Moller", True),
    ("Smith J.", "Smith J.", "John Smith", "Jack Smith", None),  # deux fois le meme : on se tait
    ("Durand P.", "Petit L.", "James Duckworth", "Moyuka Uchijima", None),
    ("Arevalo M./Pavic M.", "Bolelli S./Vavassori A.", "M Pavic/M Arevalo", "S Bolelli/A Vavassori", False),
])
def test_reconnaitre_les_joueurs(a, b, p1, p2, attendu):
    assert m._sens(a, b, p1, p2) is attendu


def test_les_vraies_lignes_du_collecteur():
    from fixtures_reelles import LIGNES_REELLES_POINTS, LIGNES_REELLES_SERIE_RECENTE
    assert m.recit(pd.DataFrame(LIGNES_REELLES_POINTS))["jeux"][0]["points"] == [0, 0]
    r = m.recit(pd.DataFrame(LIGNES_REELLES_SERIE_RECENTE))
    assert r is None, "quatre lignes sur trois cents soixante-huit : trop peu pour raconter"
    assert m.recit(pd.DataFrame()) is None


def test_les_stats_du_resultat():
    r = {"w_ace": 7, "w_df": 1, "w_svpt": 60, "w_1stIn": 39, "w_1stWon": 30, "w_2ndWon": 12, "w_SvGms": 10, "w_bpSaved": 3, "w_bpFaced": 4,
         "l_ace": 2, "l_df": 5, "l_svpt": 70, "l_1stIn": 40, "l_1stWon": 24, "l_2ndWon": 13, "l_SvGms": 10, "l_bpSaved": 6, "l_bpFaced": 9}
    s = {x["nom"]: x for x in m.stats(r)}
    assert (s["Points gagnés"]["a"], s["Points gagnés"]["b"]) == (42 + 70 - 37, 37 + 60 - 42)
    assert (s["Premières balles"]["a"], s["Gagnés sur 2e balle"]["b"]) == (65.0, 43.3)
    assert (s["Breaks"]["a"], s["Breaks"]["b"], s["Breaks"]["sur"]) == (3, 1, [9, 4]), "les breaks de l'un, sur le service de l'autre"
    assert m.stats(dict.fromkeys(r)) == [] == m.stats({**dict.fromkeys(r), "w_ace": 3}), "ce qui manque ne vaut pas zero"
    assert [x["nom"] for x in m.stats({**r, "w_bpFaced": None})][-1] != "Breaks"


def test_le_recit_tombe_juste_sur_le_score_et_sur_les_stats():
    """Sur les soixante matchs collectes de la base inventee : jeux, breaks, points."""
    r = base.monde()["regles"].drop_duplicates("ID_MATCH").set_index("ID_MATCH")
    vus = 0
    for i in base._matchs_collectes()["ID_MATCH"]:
        if i not in r.index:
            continue
        x = r.loc[i]
        d = m.raconter(i, x["compet"], (x["winner_name"], x["loser_name"]))
        J, off = d["recit"]["jeux"], m._officiel(x["score"])
        gagnes = [sum(j["qui"] == k for j in J) for k in (0, 1)]
        assert gagnes == [sum(s[k] for s in off) for k in (0, 1)], i
        assert d["recit"]["releves"] == d["recit"]["tous"] and d["minutes"] > 30
        if d["stats"]:
            s = {x["nom"]: x for x in d["stats"]}
            assert [s["Breaks"][c] for c in "ab"] == [sum(j["break"] and j["qui"] == k for j in J) for k in (0, 1)]
            pts = [sum(p == k for j in J if not j["decisif"] for p in j["points"]) for k in (0, 1)]
            assert [s["Points gagnés"][c] for c in "ab"] == pts
            vus += 1
    assert vus > 40


def test_un_match_inconnu_ou_une_base_muette(monkeypatch):
    assert m.raconter("zz", "ATP", ("A B.", "C D.")) == {"minutes": None, "stats": [], "recit": None}

    def muette(*a, **k):
        raise RuntimeError("coupee")
    monkeypatch.setattr(m, "_evenements", muette)
    i = next(i for i in base._matchs_collectes()["ID_MATCH"].tail(20) if int(i[2:]) % 11)
    x = base.monde()["regles"].set_index("ID_MATCH").loc[[i]].iloc[0]
    d = m.raconter(i, x["compet"], (x["winner_name"], x["loser_name"]))
    assert d["stats"] and d["recit"] is None, "les points en panne n'emportent pas les stats"
    json.dumps(d, allow_nan=False)
