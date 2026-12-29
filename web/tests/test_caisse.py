"""Un depot se reconnait ; un pari, si gros soit-il, ne se prend pas pour un depot."""

import datetime as dt
import os

os.environ["TENNETVIZ_DEMO"] = "1"

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from web.serveur import caisse
from web.serveur.acces import Refus
from web.serveur.app import app


def vie(jours=40, graine=0, mouvements=()):
    """Un compte qui parie : la mise part a la pose, revient au reglement."""
    r, debut = np.random.default_rng(graine), pd.Timestamp("2026-10-01")
    evenements, gains = [], []
    for j in range(jours):
        for _ in range(45):  # de 9 h a 22 h, des engagements de 10 a 200 euros : comme les vrais
            t, m = debut + pd.Timedelta(j, "D") + pd.Timedelta(r.uniform(540, 1320), "min"), float(r.choice([50, 100, r.uniform(10, 200)]))
            fin, net = t + pd.Timedelta(r.uniform(20, 200), "min"), float(m * r.uniform(0.4, 1.5) if r.random() < 0.5 else -m)
            evenements += [(t, -m), (fin, m + net)]
            gains.append((fin + pd.Timedelta(r.uniform(-40, 40), "min"), net))
    evenements += [(pd.Timestamp(t), v) for t, v in mouvements]
    e = pd.Series([v for _, v in evenements], index=[t for t, _ in evenements]).sort_index()
    return (12000 + e.cumsum()), pd.Series([v for _, v in gains], index=[t for t, _ in gains])


@pytest.mark.parametrize("graine", range(8))
def test_des_paris_seuls_ne_font_AUCUN_mouvement(graine):
    assert caisse.reperer(*vie(graine=graine)) == []


@pytest.mark.parametrize("montant", [-3300, 1000, -1000, 2500])
@pytest.mark.parametrize("graine", range(3))
def test_un_mouvement_est_vu_a_son_heure_et_a_l_euro(montant, graine):
    t = "2026-10-21 14:00:44"
    vus = caisse.reperer(*vie(graine=graine, mouvements=[(t, montant)]))
    assert [(str(m["t"]), m["montant"], m["exact"]) for m in vus] == [(t, montant, True)]


def test_deux_mouvements_proches():
    vus = caisse.reperer(*vie(mouvements=[("2026-10-20 09:00", 2000), ("2026-10-22 18:00", -5000)]))
    assert [m["montant"] for m in vus] == [2000, -5000]


def test_trop_recent_on_attend():
    s, g = vie(jours=20, mouvements=[("2026-10-20 23:00", -3000)])
    assert caisse.reperer(s, g) == []


def test_zero_n_est_pas_un_solde():
    assert not caisse.noter(99, pd.Timestamp("2026-10-01"), 0.0) and not caisse.noter(99, pd.Timestamp("2026-10-01"), float("nan"))
    assert caisse.noter(99, pd.Timestamp("2026-10-01"), 10.0) and not caisse.noter(99, pd.Timestamp("2026-10-02"), 10.0)


def test_la_page_et_ses_corrections():
    c = TestClient(app)
    assert c.get("/api/caisse").status_code == 401 and c.post("/api/caisse", json={"t": "x"}).status_code == 401
    c.post("/api/connexion", json={"identifiant": "demo", "passe": "demo"})
    r = c.get("/api/caisse").json()
    assert sorted(m["montant"] for m in r["mouvements"]) == [-1000, 1500] and (r["depose"], r["retire"]) == (1500, 1000)
    t = next(m["t"] for m in r["mouvements"] if m["montant"] < 0)
    r = c.post("/api/caisse", json={"t": t, "montant": -1200}).json()
    assert r["retire"] == 1200 and next(m for m in r["mouvements"] if m["t"] == t)["corrige"]
    r = c.post("/api/caisse", json={"t": t, "montant": 0}).json()
    assert r["retire"] == 0 and len(r["mouvements"]) == 2, "ecarte, pas perdu"
    assert c.post("/api/caisse", json={"t": t}).json()["retire"] == 1000
    assert c.post("/api/caisse", json={"t": "2020-01-01T00:00:00", "montant": 5}).status_code == 404


# ── Les frais ─────────────────────────────────────────────────────────


@pytest.mark.parametrize("chaque,debut,fin,jours", [
    ("fois", "2026-02-10", None, ["2026-02-10"]), ("fois", "2027-01-01", None, []),
    ("mois", "2025-12-31", None, ["2025-12-31", "2026-01-31", "2026-02-28", "2026-03-31"]),
    ("mois", "2026-01-15", "2026-03-14", ["2026-01-15", "2026-02-15"]),
    ("an", "2024-02-29", None, ["2024-02-29", "2025-02-28", "2026-02-28"])])
def test_un_abonnement_se_compte_tout_seul(chaque, debut, fin, jours):
    assert caisse.echeances({"chaque": chaque, "debut": debut, "fin": fin}, dt.date(2026, 4, 10)) == jours


def test_noter_modifier_retirer_et_jamais_chez_un_autre():
    f = {"id": None, "nom": " Serveur 1 ", "montant": 12.5, "chaque": "mois", "debut": dt.date(2026, 1, 1), "fin": dt.date(2026, 3, 31)}
    r = caisse.noter_un_frais(1, f)
    i = r["frais"][0]["id"]
    assert r["frais"][0]["nom"] == "Serveur 1" and [p[:2] for p in r["paiements"]] == [["2026-01-01", 12.5], ["2026-02-01", 12.5], ["2026-03-01", 12.5]]
    with pytest.raises(Refus):
        caisse.noter_un_frais(8, {**f, "id": i, "montant": 1})
    caisse.retirer_un_frais(8, i)
    assert caisse.frais(8)["frais"] == [] and caisse.frais(1)["frais"][0]["montant"] == 12.5
    assert sum(p[1] for p in caisse.noter_un_frais(1, {**f, "id": i, "montant": 20})["paiements"]) == 60
    assert caisse.retirer_un_frais(1, i)["frais"] == []


@pytest.mark.parametrize("faux", [{"nom": "  "}, {"montant": 0}, {"montant": -5}, {"chaque": "jour"}, {"debut": "hier"}, {"fin": "2025-01-01"}])
def test_un_frais_mal_ecrit_est_refuse(faux):
    c = TestClient(app)
    c.post("/api/connexion", json={"identifiant": "demo", "passe": "demo"})
    f = {"nom": "Serveur", "montant": 10, "chaque": "mois", "debut": "2026-01-01"}
    assert c.post("/api/frais", json={**f, **faux}).status_code in (400, 422)
    assert c.get("/api/caisse").json()["frais"] == []


# ── Les transferts ────────────────────────────────────────────────────


def vu(t, montant, avant=None):
    return {"t": t, "avant": avant or t, "montant": montant, "exact": True}


def test_l_un_perd_ce_que_l_autre_recoit():
    m = {1: [vu("2026-12-04T10:00:00", 4000), vu("2026-12-20T10:00:00", 500)], 8: [vu("2026-12-04T06:31:57", -3946)],
         9: [vu("2026-12-20T09:00:00", 500), vu("2026-12-28T09:00:00", -500)]}
    assert caisse.rapprocher(m) == {(1, "2026-12-04T10:00:00"): 8, (8, "2026-12-04T06:31:57"): 1}, "deux depots, ou huit jours d'ecart : non"
    assert caisse.rapprocher(m, {(8, "2026-12-04T06:31:57")}) == {}


def test_un_mouvement_ne_sert_qu_une_fois():
    m = {1: [vu("2026-12-04T10:00:00", 1000)], 8: [vu("2026-12-04T09:00:00", -1000)], 9: [vu("2026-12-04T02:00:00", -1000)]}
    assert caisse.rapprocher(m) == {(1, "2026-12-04T10:00:00"): 8, (8, "2026-12-04T09:00:00"): 1}


def test_recu_puis_renvoye_en_partie_pendant_l_arret_du_robot():
    """Le solde ne montre que la difference : les deux notes l'expliquent ensemble."""
    notes = [{"id": 1, "jour": "2026-12-29", "montant": 4000}, {"id": 2, "jour": "2026-12-30", "montant": -1500}, {"id": 3, "jour": "2026-12-01", "montant": 2500}]
    assert caisse.expliquer([vu("2026-12-31T10:00:00", 2500, "2026-12-29T10:55:03")], notes) == ({"2026-12-31T10:00:00"}, {1, 2})
    assert caisse.expliquer([vu("2026-12-31T10:00:00", -900, "2026-12-29T10:55:03")], notes) == (set(), set())


def test_un_transfert_note_apparait_chez_les_deux(monkeypatch):
    monkeypatch.setattr(caisse, "_comptes", lambda: {71: "Max", 72: "Charles", 73: "Mael"})
    monkeypatch.setattr(caisse, "demo_active", lambda: False)
    monkeypatch.setattr(caisse, "chemin", lambda: ":memory:")
    j = dt.date(2026, 1, 5)
    a = caisse.noter_un_mouvement(71, "recu", 4000, j, 72)
    b, c = caisse.caisse(72), caisse.caisse(73)
    assert [(m["montant"], m["avec"]) for m in a["mouvements"]] == [(4000, "Charles")] and (a["depose"], a["transferts"]) == (0, 4000)
    assert [(m["montant"], m["avec"]) for m in b["mouvements"]] == [(-4000, "Max")] and (b["retire"], b["transferts"]) == (0, -4000)
    assert c["mouvements"] == [], "le troisieme n'en sait rien"
    i = a["mouvements"][0]["id"]
    with pytest.raises(Refus, match="déjà"):
        caisse.noter_un_mouvement(72, "envoye", 4000, j, 71)
    for avec in (71, 99, None):
        with pytest.raises(Refus):
            caisse.noter_un_mouvement(71, "envoye", 10, j, avec)
    with pytest.raises(Refus):
        caisse.noter_un_mouvement(71, "depot", 10, dt.date(2099, 1, 1), None)
    caisse.retirer_un_mouvement(73, i)
    assert len(caisse.caisse(71)["mouvements"]) == 1, "pas le sien : rien ne bouge"
    caisse.retirer_un_mouvement(72, i)
    assert caisse.caisse(71)["mouvements"] == []
