"""Le serveur du nouveau site. A lancer dans un environnement SANS Streamlit :

    python -m pytest web/tests -q
"""

import json
import os
import subprocess
import sys

os.environ["TENNETVIZ_DEMO"] = "1"

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from web.serveur import acces
from web.serveur.accueil import decouper
from web.serveur.app import app

import data
from calculs import preparer, synthese


@pytest.fixture
def client():
    acces._essais.clear()
    return TestClient(app)


@pytest.fixture
def connecte(client):
    assert client.post("/api/connexion", json={"identifiant": "demo", "passe": "demo"}).status_code == 200
    return client


def test_streamlit_n_est_JAMAIS_charge(connecte):
    connecte.get("/api/accueil")
    assert "streamlit" not in sys.modules


def test_la_vraie_base_est_refusee():
    """Tant que la vraie connexion n'existe pas, demarrer dessus serait ouvrir
    les vrais chiffres a « demo / demo »."""
    env = {k: v for k, v in os.environ.items() if k != "TENNETVIZ_DEMO"}
    r = subprocess.run([sys.executable, "-c", "import web.serveur.app"], env=env,
                       capture_output=True, text=True, timeout=60)
    assert r.returncode != 0 and "base fictive" in r.stderr


def test_sans_session_on_n_a_RIEN(client):
    r = client.get("/api/accueil")
    assert r.status_code == 401 and "journees" not in r.text
    client.cookies.set(acces.COOKIE, "faux.jeton.signe")
    assert client.get("/api/accueil").status_code == 401


def test_un_mauvais_mot_de_passe_puis_trop_d_essais(client):
    for _ in range(acces.ESSAIS_MAX):
        r = client.post("/api/connexion", json={"identifiant": "demo", "passe": "non"})
        assert r.status_code == 401 and "incorrect" in r.json()["detail"]
    r = client.post("/api/connexion", json={"identifiant": "demo", "passe": "demo"})
    assert r.status_code == 401 and "Trop d'essais" in r.json()["detail"]


def test_la_session_se_ferme(connecte):
    assert connecte.get("/api/session").json()["connecte"]
    connecte.post("/api/deconnexion")
    assert connecte.get("/api/accueil").status_code == 401


@pytest.mark.parametrize("unites", [False, True])
def test_les_chiffres_sont_CEUX_du_site_actuel(connecte, unites):
    """Le but de tout le chantier : les deux sites, au centime."""
    r = connecte.get("/api/accueil", params={"unites": unites}).json()
    attendu = synthese(preparer(data._prepare_bets_data_cached(1, True, r["saison"]), unites))
    j = r["journees"]
    assert sum(x["g"] for x in j) == pytest.approx(attendu["gain"], abs=0.02)
    assert sum(x["a"] for x in j) == pytest.approx(attendu["attendu"], abs=0.02)
    assert sum(x["m"] for x in j) == pytest.approx(attendu["mise"], abs=0.02)
    assert sum(x["n"] for x in j) == attendu["paris"] == r["bilan"]["paris"]
    assert sum(x["v"] for x in j) == attendu["gagnes"]
    assert r["bilan"]["roi"] == pytest.approx(attendu["roi"], abs=1e-3)
    assert [x["j"] for x in j] == sorted(x["j"] for x in j)


def test_chaque_circuit_a_SON_compte_et_SES_derniers(connecte):
    r = connecte.get("/api/accueil").json()
    d = preparer(data._prepare_bets_data_cached(1, True, r["saison"]))
    assert {x["k"] for x in r["journees"]} == {"ATP", "WTA", "Doubles"}
    for base, k in (("Atp", "ATP"), ("Wta", "WTA"), ("Doubles", "Doubles")):
        lui = d[d["Compétition"] == base]
        assert sum(x["g"] for x in r["journees"] if x["k"] == k) == pytest.approx(lui["gain"].sum(), abs=0.02)
        vus = [x for x in r["resultats"] if x["circuit"] == k]
        assert len(vus) == 6 and [x["camps"][0] for x in vus] == \
            [m.split(" - ")[0] for m in lui["Match"].iloc[::-1].head(6)]
        assert len([x for x in r["forme"] if x["circuit"] == k]) == min(40, len(lui))
    quand = [x["quand"] for x in r["resultats"]]
    assert quand == sorted(quand, reverse=True), "du plus recent au plus ancien, tous circuits meles"
    assert [x["quand"] for x in r["forme"]] == sorted(x["quand"] for x in r["forme"])


def test_en_unites_aucun_euro_ne_quitte_le_serveur(connecte):
    """Cacher un montant dans la page ne suffit pas : il ne doit pas y ETRE."""
    euros = connecte.get("/api/accueil").json()
    r = connecte.get("/api/accueil", params={"unites": True}).json()
    assert {p["mise"] for p in r["en_jeu"]} == {1.0} and r["alertes"] == []
    mises = {str(p["mise"]) for p in euros["en_jeu"]}
    brut = json.dumps(r)
    assert not any(f": {m}," in brut for m in mises if m != "1.0")
    assert "€" not in brut


def test_une_saison_inconnue_ouvre_la_plus_recente(connecte):
    assert connecte.get("/api/accueil", params={"saison": "1999"}).json()["saison"] == \
        connecte.get("/api/accueil").json()["saison"]


def test_base_injoignable_se_DIT(connecte, monkeypatch):
    def panne(*a, **k):
        raise ConnectionError("base")
    monkeypatch.setattr(data, "_prepare_bets_data_cached", panne)
    r = connecte.get("/api/accueil")
    assert r.status_code == 503 and "injoignable" in r.json()["detail"]


def test_l_accueil_d_un_premier_jour_vide(connecte, monkeypatch):
    monkeypatch.setattr(data, "_prepare_bets_data_cached", lambda *a, **k: pd.DataFrame())
    monkeypatch.setattr(data, "load_future_matchs", lambda: pd.DataFrame())
    r = connecte.get("/api/accueil")
    assert r.status_code == 200
    vu = r.json()
    assert vu["bilan"] is None and vu["journees"] == vu["en_jeu"] == vu["occasions"] == []


@pytest.mark.parametrize("score,attendu", [
    ("6-4 4-6 7-6(5)", [[6, 4], [4, 6], [7, 6]]), ("6-4 2-1 ab.", []), ("w.o.", []), (None, []),
    (float("nan"), [])])
def test_un_score_se_decoupe_ou_reste_entier(score, attendu):
    assert decouper(score) == attendu


def test_la_memoire_rend_une_COPIE_et_expire(monkeypatch):
    import memoire
    n = []

    @memoire.cache_data(ttl=10, show_spinner=False)
    def lire(x):
        n.append(x)
        return pd.DataFrame({"v": [1]})
    horloge = [100.0]
    monkeypatch.setattr(memoire.time, "monotonic", lambda: horloge[0])
    lire(1).loc[0, "v"] = 99
    assert lire(1).loc[0, "v"] == 1 and n == [1]
    horloge[0] += 11
    lire(1)
    assert n == [1, 1]
    memoire.session_state["saison"] = "2026"
    assert memoire.session_state.get("saison") is None, "aucun etat partage entre deux personnes"
