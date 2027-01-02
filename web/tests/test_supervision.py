"""La page de celui qui tient les comptes : fermee aux autres, sans rien laisser fuir."""

import importlib.util
import json
import os
from pathlib import Path

os.environ["TENNETVIZ_DEMO"] = "1"

import pytest
from fastapi.testclient import TestClient

from web.serveur import acces, supervision as s
from web.serveur.app import app

T = 1_800_000_000.0
REGLES = Path(os.getenv("TENNETPY") or Path.home() / "Documents" / "TeNNetPy") / "Prod" / "Utils" / "heartbeat.py"


@pytest.fixture
def connecte():
    acces._essais.clear()
    c = TestClient(app)
    c.post("/api/connexion", json={"identifiant": "demo", "passe": "demo"})
    return c


@pytest.fixture
def regles():
    if not REGLES.exists():
        pytest.skip("TeNNetPy absent")
    spec = importlib.util.spec_from_file_location("hb", REGLES)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def signe(job, noeud="server1", age=60, **k):
    return {"job": job, "noeud": noeud, "debut": T - age - 5, "fin": T - age, "maj": T - age, "code": 0, "lignes": None, "erreur": None,
            "echecs_consecutifs": 0, "n_tracked": None, "login_ok": None, "mail_failed": 0, "internet_ko": 0, **k}


def alerte(age, type_, gravite="⚠️", signal="tape_muette", sujet="Journal muet", **e):
    return {"t": T - age, "noeud": "server1", "signal_": signal, "gravite": gravite, "sujet": sujet, "type_": type_, "entree": json.dumps(e)}


# ── Qui entre ─────────────────────────────────────────────────────────


def test_aux_autres_la_page_n_EXISTE_pas(connecte, monkeypatch):
    assert connecte.get("/api/session").json()["superviseur"] and connecte.get("/api/supervision").status_code == 200
    monkeypatch.setattr(s, "superviseurs", lambda: {8})
    assert connecte.get("/api/session").json()["superviseur"] is False
    for a in ("supervision", "supervision/ordres", "supervision/journal?noeud=server1&quoi=bet_auto"):
        r = connecte.get(f"/api/{a}")
        assert r.status_code == 404 and r.json() == {"detail": "Adresse inconnue."}


def test_sans_reglage_PERSONNE_ne_la_voit(monkeypatch):
    monkeypatch.setattr(s, "demo_active", lambda: False)
    monkeypatch.delenv("TENNETVIZ_SUPERVISEUR", raising=False)
    assert s.superviseurs() == set()
    monkeypatch.setenv("TENNETVIZ_SUPERVISEUR", "1, 8")
    assert s.superviseurs() == {1, 8}


@pytest.mark.parametrize("noeud, quoi", [("server1", "../../../etc/passwd"), ("server1", "bet_auto; id"), ("ailleurs", "bet_auto"), ("server3", "get_odds"), ("-oProxyCommand=id", "bet_auto")])
def test_on_ne_lit_QUE_les_journaux_de_la_liste(connecte, monkeypatch, noeud, quoi):
    monkeypatch.setattr(s, "_brut", lambda *a: pytest.fail("rien ne doit se lire"))
    assert connecte.get("/api/supervision/journal", params={"noeud": noeud, "quoi": quoi}).status_code == 404


def test_un_serveur_muet_se_DIT(connecte, monkeypatch):
    def muet(*a):
        raise s.Injoignable("Serveur 2 ne répond pas.")
    monkeypatch.setattr(s, "_brut", muet)
    r = connecte.get("/api/supervision/journal?noeud=server2&quoi=bet_auto")
    assert r.status_code == 503 and "Serveur 2" in r.json()["detail"]


# ── Rien ne fuit ──────────────────────────────────────────────────────


@pytest.mark.parametrize("ligne, secret", [
    ("WS error: {'set-cookie': 'BIAB_AN=abc123; Path=/', 'x': 1}", "abc123"), ("Authorization: Bearer abc.def", "abc.def"),
    ("mysql+pymysql://moi:S3cret!@hote:3306/", "S3cret!"), ("password=Azerty12", "Azerty12"), ("{'x-csrf-token': 'zz9'}", "zz9"),
    ("écrit à quelqu.un@exemple.fr", "quelqu.un"), ("jeton 4f9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c fin", "4f9a8b7c6d5e"), ('"api_key": "k-42"', "k-42")])
def test_un_secret_ne_sort_JAMAIS(ligne, secret):
    assert secret not in s.masquer(ligne) and "***" in s.masquer(ligne)
    assert secret not in json.dumps([s.lire_lignes(ligne), s.grouper("ERROR " + ligne)], ensure_ascii=False)


def test_une_ligne_ordinaire_reste_ENTIERE():
    for x in ("02/01/2027 10:21:17 - 😴 #9 Pas de matchs à jouer — pause 5min", "#186 | pending: ATP=57 WTA=50 DBL=16 | new=52",
              "/home/ubuntu/Documents/TeNNetPy/Prod/Models/wta/kelly_strat.json"):
        assert s.masquer(x) == x


# ── Ce qu'elle dit ────────────────────────────────────────────────────


def test_les_regles_sont_CELLES_des_emails(regles):
    l = [signe("bet_auto", age=60, login_ok=1, n_tracked=4), signe("orbit_search", "server2", age=4 * 3600), signe("watchdog"), signe("watchdog", "server2"),
         signe("watchdog", "server3", age=7200), signe("update_stats", "server2", code=1, echecs_consecutifs=3, erreur="Traceback\nKeyError: 'x'")]
    t = {(x["job"], x["noeud"]): x for x in s.taches(l, regles, T)}
    assert t["bet_auto", "server1"]["niveau"] == "ok"
    assert t["orbit_search", "server2"]["niveau"] == "agir" and "4 h" in t["orbit_search", "server2"]["dit"]
    assert t["watchdog", "server3"]["dit"] == "Serveur muet depuis 2 h"
    assert t["update_stats", "server2"]["niveau"] == "surveiller" and t["update_stats", "server2"]["raison"] == "KeyError: 'x'"


def test_un_robot_arrete_ou_deconnecte(regles):
    arrete = s.taches([signe("bet_auto", age=3600)], regles, T)[0]
    assert arrete["niveau"] == "agir" and "Arrêté" in arrete["dit"]
    assert "OrbitX" in s.taches([signe("bet_auto", login_ok=0, n_tracked=3)], regles, T)[0]["dit"]
    # Aucun match suivi : il ne se connecte pas, ce n'est pas une panne.
    assert s.taches([signe("bet_auto", login_ok=0, n_tracked=0)], regles, T)[0]["niveau"] == "ok"


def test_une_tache_discrete_ne_se_montre_que_si_elle_ECHOUE(regles):
    assert s.taches([signe("integrite_wta_a")], regles, T) == []
    assert s.taches([signe("integrite_wta_a", code=1, echecs_consecutifs=1)], regles, T)[0]["niveau"] == "info"


def test_une_alerte_s_ouvre_se_repete_et_se_ferme():
    ouvertes, tout = s.histoire([alerte(9000, "alerte", corps="rien depuis 1 h"), alerte(6000, "alerte"), alerte(3000, "retabli")], [], T)
    assert ouvertes == [] and len(tout) == 1 and tout[0]["dure"] == "100 min"
    ouvertes, _ = s.histoire([alerte(9000, "alerte"), alerte(6000, "alerte")], [], T)
    assert len(ouvertes) == 1
    # Un redemarrage efface l'etat du robot : l'alerte ne dira jamais qu'elle est finie.
    assert s.histoire([alerte(4 * 86400, "alerte")], [], T)[0] == []


def test_un_passage_rate_ne_se_dit_qu_UNE_fois():
    e = {"job": "orbit_results", "noeud": "server3", "t": T - 900, "code": 2, "erreur": "a\nTimeoutError: trop long\n"}
    _, tout = s.histoire([alerte(800, "alerte", "ℹ️", "echec_orbit_results"), alerte(100, "retabli", "⚠️", "echec_orbit_results")], [e], T)
    assert [x["titre"] for x in tout] == ["Résultats OrbitX : un passage raté"] and tout[0]["detail"] == "TimeoutError: trop long"


def test_le_niveau_de_chaque_ligne():
    l = s.lire_lignes("02/01/2027 10:00:00 INFO alerte 🚨 x → ok\n02/01/2027 10:00:01 - alerte 🚨 x → ok\n02/01/2027 10:00:02 WARNING lent\n"
                      "02/01/2027 10:00:03 ERROR non\nTraceback (most recent call last):\n  File x\nKeyError: 1\n02/01/2027 10:00:04 - suite")
    assert [x["n"] for x in l] == ["", "", "avis", "erreur", "erreur", "erreur", "erreur", ""]


def test_les_memes_problemes_ENSEMBLE_et_le_train_train_a_la_fin():
    g = s.grouper("02/01/2027 10:00:00 ERROR match 12 perdu\n02/01/2027 11:30:00 ERROR match 15 perdu\n"
                  "02/01/2027 12:00:00 ERROR Connection to remote host was lost\n02/01/2027 12:01:00 INFO ⚠️ x → ok")
    assert [(x["fois"], x["heure"], x["habituel"]) for x in g] == [(2, "11:30", False), (1, "12:00", True)]


def test_un_journal_sur_place(monkeypatch, tmp_path):
    (tmp_path / "logs").mkdir()
    (tmp_path / "logs" / "bet_auto.log").write_text("02/01/2027 10:00:00 INFO un\n02/01/2027 10:00:01 ERROR deux\n", encoding="utf-8")
    monkeypatch.setenv("TENNETPY", str(tmp_path))
    monkeypatch.setenv("TENNETVIZ_MACHINES", "1=server1")
    monkeypatch.setattr(s, "demo_active", lambda: False)
    s._lus.clear()
    r = s.journal("server1", "bet_auto", False, "")
    assert [x["n"] for x in r["lignes"]] == ["", "erreur"]
    assert s.journal("server1", "bet_auto", False, r["marque"]) == {"marque": r["marque"], "pareil": True}
    assert s.journal("server1", "bet_auto", True, "")["groupes"][0]["fois"] == 1
    with pytest.raises(s.Injoignable):
        s.journal("server1", "get_odds", False, "")
    s._lus.clear()
