"""Le serveur du nouveau site. A lancer dans un environnement SANS Streamlit :

    python -m pytest web/tests -q
"""

import os
import re
import subprocess
import sys

os.environ["TENNETVIZ_DEMO"] = "1"

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from web.serveur import acces
from web.serveur import donnees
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


ADRESSES = ["suivi", "caisse", "paris", "fiche?id=x", "direct", "direct/match?ids=1", "sante", "couverture?debut=2026-01-01",
            "cotes", "collecte", "collecte/match?ids=1", "compte", "supervision", "supervision/ordres", "supervision/journal?noeud=server1&quoi=bet_auto"]
#: Celles qui changent quelque chose : une session aussi, et rien d'autre.
ACTIONS = {"compte/passe": {"nouveau": "x" * 20}, "compte/deconnecter": {},
           "frais": {"nom": "Serveur", "montant": 10, "chaque": "mois", "debut": "2026-01-01"}, "frais/retirer": {"id": 1},
           "caisse/noter": {"quoi": "depot", "montant": 10, "jour": "2026-01-01"}, "caisse/retirer": {"id": 1}, "caisse/separer": {"t": "x"}}
OUVERTES = {"session", "connexion", "connexion/code", "connexion/verifier", "deconnexion", "{reste:path}"}


def test_streamlit_n_est_JAMAIS_charge(connecte):
    for a in ADRESSES:
        connecte.get(f"/api/{a}")
    assert "streamlit" not in sys.modules


def test_sans_base_le_serveur_le_DIT_et_ne_demarre_pas(tmp_path):
    """Ni demonstration demandee, ni adresse : surtout pas des chiffres inventes
    pris pour les vrais."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("TENNETVIZ_")} | {"HOME": str(tmp_path)}
    r = subprocess.run([sys.executable, "-c", "import web.serveur.app"], env=env,
                       capture_output=True, text=True, timeout=60)
    assert r.returncode != 0 and "Aucune base" in r.stderr


@pytest.mark.parametrize("adresse", ADRESSES)
def test_sans_session_on_n_a_RIEN(client, adresse):
    r = client.get(f"/api/{adresse}")
    assert r.status_code == 401 and set(r.json()) == {"detail"}
    client.cookies.set(acces.COOKIE, "faux.jeton.signe")
    assert client.get(f"/api/{adresse}").status_code == 401


def test_aucune_adresse_n_est_oubliee_par_ces_tests():
    vues = {r.path.removeprefix("/api/") for r in app.routes if getattr(r, "path", "").startswith("/api/")}
    assert vues - {a.split("?")[0] for a in ADRESSES} - set(ACTIONS) == OUVERTES


@pytest.mark.parametrize("adresse", ACTIONS)
def test_sans_session_on_ne_CHANGE_rien(client, adresse):
    assert client.post(f"/api/{adresse}", json=ACTIONS[adresse]).status_code == 401


def test_un_mauvais_mot_de_passe_puis_trop_d_essais(client):
    for _ in range(acces.ESSAIS_MAX):
        r = client.post("/api/connexion", json={"identifiant": "demo", "passe": "non"})
        assert r.status_code == 401 and "incorrect" in r.json()["detail"]
    r = client.post("/api/connexion", json={"identifiant": "demo", "passe": "demo"})
    assert r.status_code == 401 and "Trop d'essais" in r.json()["detail"]


def test_la_session_se_ferme(connecte):
    assert connecte.get("/api/session").json()["connecte"]
    connecte.post("/api/deconnexion")
    assert connecte.get("/api/suivi").status_code == 401


def en_objets(r):
    return [dict(zip(r["colonnes"], ligne)) for ligne in r["lignes"]]


@pytest.mark.parametrize("saison", ["2026", "2025", "Toutes"])
def test_les_chiffres_sont_CEUX_du_site_actuel(connecte, saison):
    """Le but de tout le chantier : les deux sites, au centime."""
    r = connecte.get("/api/paris", params={"saison": saison}).json()
    d, p = preparer(data._prepare_bets_data_cached(1, True, saison)), en_objets(r)
    s = synthese(d)
    assert r["saison"] == saison and len(p) == s["paris"]
    for ici, la in (("gain", "gain"), ("mise", "mise"), ("attendu", "attendu")):
        assert sum(x[ici] for x in p) == pytest.approx(s[la], abs=0.02), ici
    assert [x["quand"] for x in p] == sorted(x["quand"] for x in p)
    assert [x["joueur"] for x in p] == d["player_bet"].tolist()
    assert {x["circuit"] for x in p} <= {"ATP", "WTA", "Doubles"}


def test_une_saison_inconnue_ouvre_la_plus_recente(connecte):
    recente = connecte.get("/api/suivi").json()["saisons"][0]
    assert connecte.get("/api/paris", params={"saison": "1999"}).json()["saison"] == recente


def test_les_paris_en_cours_gardent_leurs_montants(connecte):
    e = connecte.get("/api/suivi").json()["en_cours"]
    d = data._prepare_bets_data_cached(1, False, None)
    assert len(e) == len(d) and sum(x["mise"] for x in e) == pytest.approx(d["Mise"].sum(), abs=0.01)
    assert sum(x["possible"] for x in e) == pytest.approx((d["Mise"] * (d["Cote"] - 1)).sum(), abs=0.02)
    assert [x["quand"] for x in e] == sorted(x["quand"] for x in e)


def test_les_opportunites_deduisent_la_commission(connecte):
    from occasions import occasions, preparer as preparer_les_matchs
    a = connecte.get("/api/suivi").json()["a_venir"]
    py = occasions(preparer_les_matchs(data.load_future_matchs()), 1000)
    assert sum(x["a"]["ok"] + x["b"]["ok"] for x in a) == len(py)
    ex = next(c for x in a for c in (x["a"], x["b"]) if c["exchange"] and c["prix"] and c["juste"])
    assert ex["marge"] < (ex["prix"] / ex["juste"] - 1) * 100


def test_la_fiche_met_les_deux_joueurs_face_a_face(connecte):
    p = en_objets(connecte.get("/api/paris").json())
    for o in (p[-1], next(x for x in reversed(p) if x["circuit"] == "Doubles")):
        f = connecte.get("/api/fiche", params={k: o[k] for k in ("id", "tennet", "circuit")}).json()
        assert len(f["mesures"]) > 3 and all(m["a"] is not None for m in f["mesures"]), o["circuit"]
    assert connecte.get("/api/fiche", params={"id": "inconnu"}).json() == {
        "modele": [], "marche": [], "mesures": [], "match": {"minutes": None, "stats": [], "recit": None}}


def test_le_direct_et_le_detail_d_un_match(connecte):
    d = connecte.get("/api/direct").json()
    assert d["en_cours"] and all(len(m["joueurs"]) == 2 for m in d["en_cours"] + d["finis"])
    m = connecte.get("/api/direct/match", params={"ids": d["en_cours"][0]["event_ids"]}).json()
    assert m["serie"] and m["jeux"] and 0 < m["chance_a"] < 1
    assert len(m["recit"]["jeux"]) in (len(m["jeux"]), len(m["jeux"]) + 1), "les points du direct, eux aussi"
    assert [j["break"] for j in m["jeux"]] == [j["break"] for j in m["recit"]["jeux"]][:len(m["jeux"])]
    assert connecte.get("/api/direct/match", params={"ids": "0"}).status_code == 404


def test_la_position_du_direct_est_celle_de_la_liste(connecte):
    d = connecte.get("/api/direct").json()
    engage = [m for m in d["en_cours"] if any(j["engage"] for j in m["joueurs"])]
    assert engage, "la base fictive porte au moins un pari en direct"
    for m in engage:
        p = connecte.get("/api/direct/match", params={"ids": m["event_ids"]}).json()["positions"]
        for cote, j in zip("ab", m["joueurs"]):
            assert (p[cote]["mise"] if cote in p else None) == j["engage"]


def test_le_carnet_juge_un_lay_comme_le_ROBOT(connecte):
    from carnet import avantage_du_lay, preparer as preparer_le_carnet
    r = connecte.get("/api/cotes").json()
    t = preparer_le_carnet(data.load_ws_odds_monitor(), pd.Timestamp(r["maintenant"]))
    assert len(r["marches"]) == len(t) > 0
    assert sum(m["a"]["ok"] + m["b"]["ok"] for m in r["marches"]) == int(t["home_occasion"].sum() + t["away_occasion"].sum())
    for m in r["marches"]:
        for moi, lui in ((m["a"], m["b"]), (m["b"], m["a"])):
            assert len(moi["back"]) == len(moi["lay"]) == 3
            # Layer un joueur, c'est parier sur l'AUTRE : sa cote juste compte, pas celle du joueur.
            prix = min(p for p, _ in moi["lay"] if p)
            assert moi["avantage"] == pytest.approx(avantage_du_lay(prix, lui["juste"]), abs=1e-3)


def test_la_collecte_garde_ses_seuils_et_ses_trous(connecte, monkeypatch):
    import live_data
    r = connecte.get("/api/collecte").json()
    assert [i["cle"] for i in r["indicateurs"]] == list(live_data.INDICATEURS_QA)
    assert [j["jour"] for j in r["jours"]] == sorted((j["jour"] for j in r["jours"]), reverse=True)
    vrai = live_data.charger_bilan_qa()
    vrai.loc[vrai.index[-1], "match_rate"] = float("nan")
    monkeypatch.setattr(live_data, "charger_bilan_qa", lambda: vrai)
    j = connecte.get("/api/collecte").json()["jours"][0]
    assert j["match_rate"] == {"valeur": None, "verdict": "sans_mesure"}, "pas de mesure n'est pas 0 %"


def test_une_rencontre_a_deux_identifiants_n_en_fait_qu_une(connecte, monkeypatch):
    import live_data
    p = live_data.charger_matchs_passes()
    double = p.iloc[[0]].assign(event_id="42", matched=0)
    monkeypatch.setattr(live_data, "charger_matchs_passes", lambda: pd.concat([p, double], ignore_index=True))
    m = connecte.get("/api/collecte").json()["matchs"]
    assert len(m) == p["match_id"].nunique()
    vu = next(x for x in m if "42" in x["ids"].split(","))
    assert str(p.iloc[0]["event_id"]) in vu["ids"] and vu["apparie"] == bool(int(p.iloc[0]["matched"]))
    d = connecte.get("/api/collecte/match", params={"ids": vu["ids"]}).json()
    assert set(d) == {"releves", "score", "serie"}


@pytest.mark.parametrize("adresse,cible", [("paris", "_prepare_bets_data_cached"), ("suivi", "_prepare_bets_data_cached"),
                                           ("couverture?debut=2026-01-01", "load_players_betfair_coverage"),
                                           ("cotes", "load_ws_odds_monitor")])
def test_base_injoignable_se_DIT(connecte, monkeypatch, adresse, cible):
    def panne(*a, **k):
        raise ConnectionError("base")
    monkeypatch.setattr(data, cible, panne)
    r = connecte.get(f"/api/{adresse}")
    assert r.status_code == 503 and "injoignable" in r.json()["detail"]


def test_une_panne_des_matchs_a_venir_n_emporte_pas_le_reste(connecte, monkeypatch):
    def panne(*a, **k):
        raise ConnectionError("cotes")
    monkeypatch.setattr(data, "load_future_matchs", panne)
    r = connecte.get("/api/suivi").json()
    assert r["a_venir"] is None and r["en_cours"], "illisible n'est pas « aucun match »"


def test_un_premier_jour_vide(connecte, monkeypatch):
    def rien(*a, **k):
        return pd.DataFrame()
    rien.clear = lambda: None  # comme la vraie, qui sait oublier
    monkeypatch.setattr(data, "_prepare_bets_data_cached", rien)
    monkeypatch.setattr(data, "load_future_matchs", lambda: pd.DataFrame())
    assert connecte.get("/api/paris").json()["lignes"] == []
    r = connecte.get("/api/suivi").json()
    assert r["en_cours"] == r["a_venir"] == []


def test_rien_d_illisible_ne_part_au_navigateur():
    from math import inf, nan
    assert donnees.propre({"a": nan, "b": [inf, pd.NaT, None], "c": pd.Timestamp("2026-01-02 03:04")}) == \
        {"a": None, "b": [None, None, None], "c": "2026-01-02T03:04"}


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


def test_aucun_match_sans_marche_n_est_pas_une_PANNE(monkeypatch):
    """Vide se dit `[]`, illisible se dit `None` : la page ne les confond pas."""
    colonnes = ["compet", "ID_MATCH", "tourney_name", "tourney_level", "round", "surface", "tourney_date",
                "winner_name", "loser_name"]
    monkeypatch.setattr(data, "_prepare_bets_data_cached", lambda *a: pd.DataFrame())
    monkeypatch.setattr(donnees, "retards", lambda *a: pd.DataFrame())
    lire = getattr(data.load_future_matchs_missing_betfair, "__wrapped__", data.load_future_matchs_missing_betfair)
    monkeypatch.setattr(data, "load_future_matchs_missing_betfair", lire)

    monkeypatch.setattr(data, "read_sql_query", lambda *a, **k: pd.DataFrame(columns=colonnes))
    assert donnees.sante(1)["orphelins"] == []

    def en_panne(*a, **k):
        raise RuntimeError("base muette")

    monkeypatch.setattr(data, "read_sql_query", en_panne)
    assert donnees.sante(1)["orphelins"] is None


def test_ce_que_le_navigateur_garde(client):
    """La page se redemande toujours ; ses fichiers, nommes d'apres leur contenu, jamais."""
    page = client.get("/")
    assert page.headers["cache-control"] == "no-cache"
    fichiers = re.findall(r"assets/[\w.-]+", page.text)
    assert len(fichiers) >= 2
    for f in fichiers:
        assert "immutable" in client.get(f"/{f}").headers["cache-control"]
    assert "immutable" not in client.get("/assets/parti.js").headers["cache-control"], "un fichier absent ne se retient pas"
    assert client.get("/api/session").headers["cache-control"] == "no-store"


def test_aucun_moteur_de_recherche_n_a_a_montrer_ce_site(client):
    for a in ("/", "/api/session", "/robots.txt"):
        assert "noindex" in client.get(a).headers["x-robots-tag"], a
    assert client.get("/robots.txt").text.splitlines() == ["User-agent: *", "Disallow: /"]
