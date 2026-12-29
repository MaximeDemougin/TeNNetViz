"""Le site sur un VRAI MySQL : memes requetes, memes types, memes droits qu'en
production ; seules les lignes sont inventees (`base_mysql.py`).

Le test central : a donnees egales, le site branche sur MySQL repond comme la
demonstration. Sans `mysqld` sur la machine, tout ce fichier est saute.
"""

import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from http.cookiejar import CookieJar
from pathlib import Path

import pytest

os.environ["TENNETVIZ_DEMO"] = "1"
import web.serveur  # noqa: E402,F401 -- choisit l'hote AVANT `data`
from web.tests.base_mysql import COMPTES, Serveur, disponible  # noqa: E402

pytestmark = pytest.mark.skipif(not disponible(), reason="mysqld n'est pas installe")
RACINE = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def mysql():
    with Serveur() as s:
        yield s


def _environnement(url: str, **plus) -> dict:
    garde = {k: v for k, v in os.environ.items() if not k.startswith("TENNETVIZ_")}
    return {**garde, "TENNETVIZ_DB_URL": url, "TENNETVIZ_SECRET": "secret-de-test",
            "TENNETVIZ_DATA_CACHE_TTL_INPLAY": "1", **plus}


class Navigateur:
    """Une personne : ses temoins de connexion, et rien d'autre."""

    def __init__(self, adresse):
        self.adresse, self.temoins = adresse, CookieJar()
        self.o = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.temoins))

    def __call__(self, chemin, corps=None, **entetes):
        r = urllib.request.Request(self.adresse + chemin, None if corps is None else json.dumps(corps).encode(),
                                   {"Content-Type": "application/json", **entetes})
        try:
            with self.o.open(r, timeout=40) as x:
                return x.status, json.loads(x.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def entrer(self, compte=1):
        nom, passe = COMPTES[compte]
        statut, d = self("/api/connexion", {"identifiant": nom, "passe": passe})
        assert statut == 200, d
        return d


@pytest.fixture
def lancer(mysql):
    en_route = []

    def _lancer(url=None, **plus):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        p = subprocess.Popen([sys.executable, "-m", "uvicorn", "web.serveur.app:app", "--port", str(port),
                              "--log-level", "warning"], cwd=RACINE, env=_environnement(url or mysql.url, **plus),
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        en_route.append(p)
        for _ in range(120):
            try:
                socket.create_connection(("127.0.0.1", port), 0.2).close()
                return f"http://127.0.0.1:{port}"
            except OSError:
                time.sleep(0.15)
        raise AssertionError("le serveur ne demarre pas")

    yield _lancer
    for p in en_route:
        p.terminate()
        p.wait(10)


def test_a_donnees_egales_MySQL_repond_comme_la_demonstration(lancer):
    from web.serveur import donnees

    moi = Navigateur(lancer())
    assert moi.entrer() == {"connecte": True, "nom": "camille", "demo": False}
    # Les paris regles : chaque champ de chaque ligne.
    for saison in (None, "Toutes"):
        vu = moi(f"/api/paris{'?saison=Toutes' if saison else ''}")[1]
        attendu = json.loads(json.dumps(donnees.paris(1, saison)))
        assert vu["saison"] == attendu["saison"] and vu["surfaces"] == attendu["surfaces"]
        assert len(vu["lignes"]) == len(attendu["lignes"]) > 500
        c = vu["colonnes"]
        cle = lambda x: (x[c.index("id")], x[c.index("joueur")], x[c.index("mise")])  # noqa: E731
        for a, b in zip(sorted(vu["lignes"], key=cle), sorted(attendu["lignes"], key=cle)):
            for nom, x, y in zip(c, a, b):
                assert x == (pytest.approx(y, abs=0.006) if isinstance(y, float) else y), (nom, a, b)
    # Le suivi : les memes paris en cours, les memes matchs a venir.
    vu, attendu = moi("/api/suivi")[1], json.loads(json.dumps(donnees.suivi(1)))
    assert vu["bankroll"] == attendu["bankroll"] and vu["saisons"] == attendu["saisons"]
    par = lambda s: {(p["id"], p["joueur"]): p for p in s["en_cours"]}  # noqa: E731
    assert par(vu).keys() == par(attendu).keys() and len(par(vu)) > 5
    for k, p in par(attendu).items():
        for nom, y in p.items():
            if nom != "lien":  # la demonstration n'en donne pas
                x = par(vu)[k][nom]
                assert x == (pytest.approx(y, abs=0.02) if isinstance(y, float) else y), (nom, k)
        assert par(vu)[k]["lien"].startswith("https://www.flashscore.fr/match/")
    assert {m["id"] for m in vu["a_venir"]} == {m["id"] for m in attendu["a_venir"]} and len(vu["a_venir"]) > 5


def test_toutes_les_adresses_repondent(lancer):
    moi = Navigateur(lancer())
    moi.entrer()
    s = moi("/api/suivi")[1]
    p = s["en_cours"][-1]
    direct = moi("/api/direct")[1]
    assert direct["en_cours"]
    from demo import base
    ident = str(base._direct_maintenant()["event_id"].iloc[0])
    f = moi(f"/api/fiche?id={p['id']}&tennet={p['tennet']}&circuit={p['circuit']}")[1]
    assert f["modele"] and f["marche"]
    assert moi(f"/api/direct/match?ids={ident}")[1]["serie"]
    assert moi(f"/api/collecte/match?ids={ident}")[1]["releves"] > 0
    assert moi("/api/cotes")[1]["marches"]
    assert len(moi("/api/collecte")[1]["jours"]) == 14
    assert moi("/api/couverture?debut=2026-01-01")[1]["joueurs"]
    assert moi("/api/sante")[1]["orphelins"] is not None


@pytest.mark.parametrize("premier", ["suivi", "paris"])
def test_un_pari_qui_se_regle_passe_AUSSITOT_dans_les_gains(lancer, mysql, premier):
    """Garde dix minutes en memoire, il n'etait ni en cours ni regle. Et le site
    demande les deux ensemble : l'ordre d'arrivee ne doit rien changer."""
    moi = Navigateur(lancer())
    moi.entrer()
    avant = moi("/api/paris")[1]
    x = next(p for p in moi("/api/suivi")[1]["en_cours"] if p["circuit"] == "ATP")
    regles = lambda d: {y[d["colonnes"].index("id")] for y in d["lignes"]}  # noqa: E731
    assert x["id"] not in regles(avant)
    try:
        mysql.executer("UPDATE TeNNet.men_matchs SET match_settled = 1, score = '6-4 6-4', saison = :s WHERE ID_MATCH = :i",
                       s=avant["saison"], i=x["id"])
        time.sleep(2.2)  # la memoire des paris en cours : une seconde dans ces tests, trente en vrai
        if premier == "suivi":
            assert x["id"] not in {p["id"] for p in moi("/api/suivi")[1]["en_cours"]}
        assert x["id"] in regles(moi("/api/paris")[1])
    finally:
        mysql.executer("UPDATE TeNNet.men_matchs SET match_settled = 0, score = NULL, saison = NULL WHERE ID_MATCH = :i", i=x["id"])


def test_chacun_ne_voit_que_SES_paris(lancer):
    adresse = lancer()
    moi, autre = Navigateur(adresse), Navigateur(adresse)
    moi.entrer(1), autre.entrer(2)
    a, b = moi("/api/paris?saison=Toutes")[1], autre("/api/paris?saison=Toutes")[1]
    assert 0 < len(b["lignes"]) <= 10 < len(a["lignes"])
    assert {x[b["colonnes"].index("mise")] for x in b["lignes"]} <= {7.0, 14.0, 21.0}
    assert autre("/api/suivi")[1]["en_cours"] == [] and autre("/api/suivi")[1]["bankroll"] == 300


def test_la_porte(lancer, mysql):
    adresse = lancer()
    moi = Navigateur(adresse)
    for nom, passe in (("camille", "raquette-8"), ("camille", ""), ("inconnue", "raquette-7"), ("demo", "demo"),
                       ("camille' OR '1'='1", "x"), ("camille", "' OR ''='")):
        statut, d = moi("/api/connexion", {"identifiant": nom, "passe": passe})
        assert statut == 401 and "incorrect" in d["detail"], (nom, statut)
        assert moi("/api/suivi")[0] == 401
    assert Navigateur(adresse).entrer()["nom"] == "camille"
    # Derriere nginx, l'adresse comptee est celle du visiteur, pas celle de nginx.
    for _ in range(8):
        assert moi("/api/connexion", {"identifiant": "camille", "passe": "non"}, **{"X-Forwarded-For": "203.0.113.9"})[0] == 401
    bon = {"identifiant": "camille", "passe": COMPTES[1][1]}
    assert "Trop d'essais" in moi("/api/connexion", bon, **{"X-Forwarded-For": "203.0.113.9"})[1]["detail"]
    assert moi("/api/connexion", bon, **{"X-Forwarded-For": "203.0.113.10"})[0] == 200


def test_changer_de_mot_de_passe_ferme_les_sessions(lancer, mysql):
    import hashlib
    adresse = lancer()
    moi = Navigateur(adresse)
    moi.entrer()
    assert moi("/api/session")[1]["connecte"]
    ancien = hashlib.md5(COMPTES[1][1].encode()).hexdigest()
    try:
        mysql.executer("UPDATE FootNet.Users SET password_st = :p WHERE ID_USER = 1", p=hashlib.md5(b"neuf").hexdigest())
        neuf = Navigateur(adresse)
        assert neuf("/api/connexion", {"identifiant": "camille", "passe": "neuf"})[0] == 200
        assert neuf("/api/suivi")[0] == 200
        assert moi("/api/suivi")[0] == 401, "l'ancienne session est fermee"
    finally:
        mysql.executer("UPDATE FootNet.Users SET password_st = :p WHERE ID_USER = 1", p=ancien)


def test_une_session_survit_a_un_redemarrage_et_pas_a_un_autre_secret(lancer):
    moi = Navigateur(lancer())
    moi.entrer()
    for secret, attendu in (("secret-de-test", True), ("un-autre", False)):
        moi.adresse = lancer(TENNETVIZ_SECRET=secret)
        assert moi("/api/session")[1]["connecte"] is attendu


def test_seuls_les_comptes_admis_entrent(lancer):
    adresse = lancer(TENNETVIZ_COMPTES="1")
    Navigateur(adresse).entrer(1)
    nom, passe = COMPTES[2]
    assert Navigateur(adresse)("/api/connexion", {"identifiant": nom, "passe": passe})[0] == 401


def test_base_coupee_on_le_DIT(lancer):
    """Ni « mot de passe incorrect », ni page vide."""
    moi = Navigateur(lancer("mysql+pymysql://site:factice@127.0.0.1:1/"))
    statut, d = moi("/api/connexion", {"identifiant": "camille", "passe": COMPTES[1][1]})
    assert statut == 503 and "injoignable" in d["detail"]


def test_le_site_ne_peut_RIEN_ecrire(mysql):
    """Le compte MySQL du test a tous les droits : c'est la session qui refuse."""
    code = """
import web.serveur, sqlalchemy as sa
from db_utils import db_utils as b
avant = len(b.read_sql_query("TeNNet", "SELECT ID_BET FROM Bet"))
for sql in ("DELETE FROM Bet", "UPDATE FootNet.Users SET bankroll = 0", "DROP TABLE Bet", "INSERT INTO odds (id) VALUES ('x')"):
    try:
        with b._get_engine("TeNNet").connect() as c: c.execute(sa.text(sql)); c.commit()
    except sa.exc.OperationalError as e: assert "READ ONLY" in str(e), e
    else: raise SystemExit("ECRIT : " + sql)
    try: b.read_sql_query("TeNNet", sql)
    except PermissionError: pass
    else: raise SystemExit("ACCEPTE : " + sql)
for f, a in ((b.execute_query, ("TeNNet", "DELETE FROM Bet")), (b.delete_rows, ("TeNNet", "Bet", "1=1")), (b.drop_table, ("TeNNet", "Bet"))):
    try: f(*a)
    except PermissionError: pass
    else: raise SystemExit("ACCEPTE : " + f.__name__)
assert avant == len(b.read_sql_query("TeNNet", "SELECT ID_BET FROM Bet"))
print("rien ecrit")
"""
    r = subprocess.run([sys.executable, "-c", code], cwd=RACINE, env=_environnement(mysql.url), capture_output=True,
                       text=True, timeout=60)
    assert r.returncode == 0 and "rien ecrit" in r.stdout, r.stdout + r.stderr[-800:]


def test_une_requete_sans_fin_est_coupee(mysql):
    code = ("import web.serveur; from db_utils.db_utils import read_sql_query as l\n"
            "l('TeNNet', 'SELECT COUNT(*) FROM Bet a, Bet b, Bet c WHERE a.odds + b.odds + c.odds > 1e9')")
    t = time.time()
    r = subprocess.run([sys.executable, "-c", code], cwd=RACINE, capture_output=True, text=True, timeout=60,
                       env=_environnement(mysql.url, TENNETVIZ_DUREE_MAX_S="1"))
    assert r.returncode != 0 and "maximum statement execution time" in r.stderr and time.time() - t < 25


def test_le_controle_passe_et_ne_dit_RIEN_de_confidentiel(mysql):
    r = subprocess.run([sys.executable, "-m", "web.verifier"], cwd=RACINE, env=_environnement(mysql.url),
                       capture_output=True, text=True, timeout=90)
    assert r.returncode == 0 and "Tout est lisible." in r.stdout, r.stdout + r.stderr[-800:]
    for secret in ("factice", "camille", "127.0.0.1", "5480", "€", "raquette"):
        assert secret not in r.stdout + r.stderr, secret
    casse = subprocess.run([sys.executable, "-m", "web.verifier"], cwd=RACINE, capture_output=True, text=True, timeout=60,
                           env=_environnement(mysql.url.replace("factice", "mauvais")))
    assert casse.returncode == 1 and "NON" in casse.stdout
    assert "mauvais" not in casse.stdout + casse.stderr and "site" not in casse.stdout.split("attend")[0]
