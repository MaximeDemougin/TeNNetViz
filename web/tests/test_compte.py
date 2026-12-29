"""Entrer, changer de mot de passe, sortir -- et surtout ne pas entrer.

Le vrai serveur, un vrai MySQL jetable, une fausse boite aux lettres.
"""

import json
import os
import sqlite3
import stat
import subprocess
import sys
import time
from pathlib import Path

import pytest

os.environ["TENNETVIZ_DEMO"] = "1"
import web.serveur  # noqa: E402,F401
from web.tests.base_mysql import COMPTES, disponible  # noqa: E402
from web.tests.test_vraie_base import Navigateur, _environnement, lancer, mysql  # noqa: E402,F401

pytestmark = pytest.mark.skipif(not disponible(), reason="mysqld n'est pas installe")
RACINE = Path(__file__).resolve().parents[2]
NOM, ANCIEN, EMAIL = COMPTES[1]
BON = "lune filet orage sept"


def coffre(adresse, sql, *p):
    c = sqlite3.connect(adresse.coffre, timeout=10)
    with c:
        r = c.execute(sql, p).fetchall()
    c.close()
    return r


def poser(moi, nouveau=BON, actuel=""):
    return moi("/api/compte/passe", {"nouveau": nouveau, "actuel": actuel})


def passe(moi, p=BON, nom=NOM):
    return moi("/api/connexion", {"identifiant": nom, "passe": p})


def test_l_ancien_mot_de_passe_n_ouvre_plus_RIEN(lancer):
    moi = Navigateur(lancer())
    for nom in (NOM, EMAIL, "inconnue"):
        statut, d = passe(moi, ANCIEN, nom)
        assert statut == 401 and "incorrect" in d["detail"] and "code" in d["detail"]
    moi.entrer()  # par un code, si
    statut, d = poser(moi, ANCIEN)
    assert statut == 400 and "ancien site" in d["detail"], "ni ne se reprend"
    assert moi.lettres(EMAIL)[0]["sujet"].endswith("ton code TeNNet")


def test_un_code_entre_une_fois_et_dans_le_navigateur_qui_l_a_demande(lancer):
    adresse = lancer()
    moi, autre = Navigateur(adresse), Navigateur(adresse, "203.0.113.7")
    code = moi.demander()
    # Quelqu'un a lu le code par-dessus l'epaule, ou en a demande un de son cote.
    assert autre("/api/connexion/verifier", {"code": code})[0] == 401
    autre.demander()
    assert autre("/api/connexion/verifier", {"code": code})[0] == 401
    assert moi("/api/connexion/verifier", {"code": f" {code[:3]} {code[3:]} "})[0] == 200, "les espaces ne genent pas"
    assert moi("/api/suivi")[0] == 200 and autre("/api/suivi")[0] == 401
    moi("/api/deconnexion", {})
    assert moi("/api/suivi")[0] == 401
    assert moi("/api/connexion/verifier", {"code": code})[0] == 401, "il a deja servi"


def test_cinq_essais_dix_minutes(lancer):
    adresse = lancer()
    moi = Navigateur(adresse)
    code = moi.demander()
    faux = "000000" if code != "000000" else "111111"
    for i in range(5):
        moi.ip = f"203.0.113.{i}"  # changer d'adresse n'en donne pas plus
        assert moi("/api/connexion/verifier", {"code": faux})[0] == 401
    assert moi("/api/connexion/verifier", {"code": code})[0] == 401, "meme le bon, au sixieme"
    code = moi.demander()
    coffre(adresse, "UPDATE codes SET fin = ?", time.time() - 1)
    statut, d = moi("/api/connexion/verifier", {"code": code})
    assert statut == 401 and "plus valable" in d["detail"]


def test_on_ne_sait_pas_qui_a_un_compte(lancer):
    moi = Navigateur(lancer())
    vrai, faux = (moi("/api/connexion/code", {"identifiant": x}) for x in (EMAIL.upper(), "personne@exemple.fr"))
    assert vrai == faux
    moi.lettres(EMAIL)
    time.sleep(0.5)
    assert len(Path(moi.adresse.boite).read_text().splitlines()) == 1, "et l'inconnu ne recoit rien"
    durees = {}
    for nom in (NOM, "inconnue"):
        t = time.perf_counter()
        for i in range(3):
            moi.ip = f"192.0.2.{i}"
            passe(moi, "un mot de passe", nom)
        durees[nom] = time.perf_counter() - t
    assert 0.5 < durees[NOM] / durees["inconnue"] < 2, durees


def test_on_ne_remplit_pas_la_boite_de_quelqu_un_ni_ne_l_enferme_dehors(lancer):
    adresse = lancer()
    moi = Navigateur(adresse)
    moi.entrer()
    n = len(moi.codes(EMAIL))
    pires = [Navigateur(adresse, f"203.0.113.{i}")("/api/connexion/code", {"identifiant": x})
             for i, x in enumerate([NOM, EMAIL] * 6)]
    assert "Trop de codes" in pires[-1][1]["detail"]
    time.sleep(1)
    assert len(moi.codes(EMAIL)) <= n + 5
    # Lui revient de son telephone : il a toujours droit a son code.
    moi("/api/deconnexion", {})
    moi.entrer()


def test_les_regles_du_mot_de_passe(lancer):
    moi = Navigateur(lancer())
    moi.entrer()
    for mauvais, dit in (("court", "Trop court"), ("aaaaaaaaaaaaaaaa", "Trop simple"), ("moi camille 2026", "identifiant"),
                         ("camille.essai ok", "identifiant")):
        statut, d = poser(moi, mauvais)
        assert statut == 400 and dit in d["detail"], mauvais
    assert poser(moi)[0] == 200
    statut, d = poser(moi)
    assert statut == 400 and "déjà" in d["detail"]


def test_le_mot_de_passe_seul_ne_suffit_que_la_ou_l_on_est_deja_venu(lancer):
    adresse = lancer()
    moi, voleur = Navigateur(adresse), Navigateur(adresse, "203.0.113.7")
    moi.entrer()
    poser(moi)
    moi("/api/deconnexion", {})
    assert passe(moi)[1]["connecte"], "le meme appareil : pas de code"
    n = len(moi.codes(EMAIL))
    statut, d = passe(voleur)
    assert statut == 200 and not d["connecte"] and d["etape"] == "code"
    assert voleur("/api/suivi")[0] == voleur("/api/compte")[0] == 401
    assert len(moi.codes(EMAIL, n + 1)) == n + 1, "et le proprietaire l'apprend"


def test_changer_de_mot_de_passe_met_les_autres_dehors(lancer):
    adresse = lancer()
    moi, tablette = Navigateur(adresse), Navigateur(adresse, "203.0.113.7")
    moi.entrer()
    poser(moi)
    tablette.entrer()
    assert len(moi("/api/compte")[1]["appareils"]) == 2
    # Un quart d'heure apres le code, l'actuel redevient obligatoire.
    coffre(adresse, "UPDATE sessions SET frais = 0")
    neuf = "autre phrase bien longue"
    for actuel in ("", "faux mot de passe"):
        statut, d = poser(moi, neuf, actuel)
        assert statut == 400 and "actuel" in d["detail"]
    assert tablette("/api/suivi")[0] == 200
    n = len(moi.lettres(EMAIL, 1, "a changé"))
    statut, d = poser(moi, neuf, BON)
    assert statut == 200 and [a["ici"] for a in d["appareils"]] == [True]
    assert tablette("/api/suivi")[0] == 401 and moi("/api/suivi")[0] == 200
    assert len(moi.lettres(EMAIL, n + 1, "a changé")) == n + 1
    assert passe(tablette)[0] == 401, "l'ancien est mort"
    assert passe(tablette, neuf)[1].get("etape") == "code", "et l'appareil est redevenu inconnu"


def test_deconnecter_un_appareil_mais_pas_ceux_des_autres(lancer):
    adresse = lancer()
    moi, tel, autre = Navigateur(adresse), Navigateur(adresse, "203.0.113.7"), Navigateur(adresse, "203.0.113.8")
    moi.entrer(), tel.entrer(), autre.entrer(2)
    a_lui = autre("/api/compte")[1]
    assert a_lui["nom"] == "dominique" and len(a_lui["appareils"]) == 1 and a_lui["emails"] == ["d•••@exemple.fr"]
    moi("/api/compte/deconnecter", {"id": a_lui["appareils"][0]["id"]})
    assert autre("/api/suivi")[0] == 200, "pas les siens, pas touche"
    vise = next(a["id"] for a in moi("/api/compte")[1]["appareils"] if not a["ici"])
    assert len(moi("/api/compte/deconnecter", {"id": vise})[1]["appareils"]) == 1
    assert tel("/api/suivi")[0] == 401 and moi("/api/suivi")[0] == 200


def test_trop_de_mots_de_passe_faux(lancer):
    adresse = lancer()
    moi = Navigateur(adresse)
    moi.entrer()
    poser(moi)
    for _ in range(8):
        assert passe(moi, "faux")[0] == 401
    assert "Trop d'essais" in passe(moi)[1]["detail"]
    # Derriere nginx, l'adresse comptee est celle du visiteur, pas celle de nginx.
    ailleurs = Navigateur(adresse, "203.0.113.10")
    assert passe(ailleurs)[0] == 200
    # Et changer d'adresse a chaque fois ne sert a rien : le compte aussi est compte.
    n = 0
    for i in range(40):
        ailleurs.ip = f"192.0.2.{i}"
        n += "Trop" not in passe(ailleurs, "faux")[1]["detail"]
    assert n <= 30


def test_les_sessions_survivent_a_un_redemarrage_et_seuls_les_admis_entrent(lancer, mysql):
    moi, autre = Navigateur(lancer()), None
    moi.entrer()
    moi.adresse = lancer()
    assert moi("/api/session")[1]["connecte"]
    autre = Navigateur(moi.adresse, "203.0.113.8")
    autre.entrer(2)
    autre.adresse = lancer(TENNETVIZ_COMPTES="1")
    assert autre("/api/suivi")[0] == 401, "plus admis : sa session s'arrete"
    n = len(autre.lettres(COMPTES[2][2]))
    assert autre("/api/connexion/code", {"identifiant": "dominique"})[0] == 200
    time.sleep(0.6)
    assert len(autre.lettres(COMPTES[2][2])) == n, "et il ne recoit rien"


def test_emails_en_panne_le_code_de_secours(lancer, mysql, tmp_path):
    adresse = lancer(TENNETVIZ_COURRIEL="false")
    moi = Navigateur(adresse)
    assert moi("/api/connexion/code", {"identifiant": NOM})[1]["panne"] is False
    time.sleep(0.5)
    assert moi("/api/connexion/code", {"identifiant": NOM})[1]["panne"] is True, "le second essai le dit"
    env = _environnement(mysql.url, tmp_path, TENNETVIZ_COURRIEL="false")
    machine = lambda *a: subprocess.run([sys.executable, "-m", "web.compte", *a], cwd=RACINE, env=env, capture_output=True,  # noqa: E731
                                        text=True, timeout=60)
    code = machine("secours", "1").stdout.split()[0]
    assert len(code) == 14
    assert moi("/api/connexion/verifier", {"code": code.lower()})[1]["connecte"]
    assert Navigateur(adresse)("/api/connexion/verifier", {"code": code})[0] == 401, "une seule fois"
    assert "1 appareil(s)" in machine("etat").stdout
    assert machine("deconnecter", "1").returncode == 0 and moi("/api/suivi")[0] == 401
    assert machine("essai", "1").returncode == 1 and machine("secours", "99").returncode == 1


def test_rien_de_lisible_ne_reste(lancer, tmp_path):
    """Ni dans le coffre, ni dans le journal : mot de passe, code, jeton, adresse."""
    adresse = lancer(TENNETVIZ_COURRIEL=f"{sys.executable} -c \"import sys; sys.exit(sys.stdin.read())\"")
    moi = Navigateur(adresse)
    moi("/api/connexion/code", {"identifiant": EMAIL})
    time.sleep(0.6)
    adresse2 = lancer()
    moi.adresse = adresse2
    code = moi.demander()
    moi("/api/connexion/verifier", {"code": code})
    poser(moi)
    jetons = [t.value for t in moi.temoins]
    assert len(jetons) == 2
    d = Path(adresse2.coffre).parent
    brut = b"".join(f.read_bytes() for f in d.iterdir())
    journaux = Path(adresse.journal).read_text() + Path(adresse2.journal).read_text()
    assert "envoi refuse" in journaux
    for secret in (BON, EMAIL, *jetons):
        assert secret.encode() not in brut and secret not in journaux, secret
    assert code not in journaux
    assert stat.S_IMODE(os.stat(adresse2.coffre).st_mode) == 0o600 and stat.S_IMODE(os.stat(d).st_mode) == 0o700
    assert brut.count(b"scrypt$16384$8$5$") >= 1


def test_le_relais_de_TeNNetPy(tmp_path):
    """`courriel_tennet.py` parle au vrai `send_mail`, ici remplace par un faux."""
    f = tmp_path / "Prod" / "Utils"
    f.mkdir(parents=True)
    (f / "mail_functions.py").write_text(
        "import json\ndef send_mail(subject='', message_text='', attachments=None, html_body=None, mail_to=None, "
        "inline_images=None, from_name=None):\n    print(json.dumps([subject, message_text, html_body, mail_to, from_name]))\n"
        "    return None if 'refus' in subject else {'id': 1}\n")
    def essai(sujet):
        m = {"a": EMAIL, "sujet": sujet, "texte": "t", "html": "<b>h</b>"}
        return subprocess.run([sys.executable, str(RACINE / "web/deploiement/courriel_tennet.py")], input=json.dumps(m),
                              env={**os.environ, "TENNETPY": str(tmp_path)}, capture_output=True, text=True)
    r = essai("123456, ton code")
    assert r.returncode == 0 and json.loads(r.stdout) == ["123456, ton code", "t", "<b>h</b>", EMAIL, "TeNNet"]
    assert essai("refus").returncode == 1
    assert not list(tmp_path.rglob("__pycache__")), "rien ne s'ecrit chez TeNNetPy"


# ── Avec les yeux et les doigts ───────────────────────────────────────


@pytest.fixture
def navigateur(lancer):
    sys.path.insert(0, str(RACINE / "tests"))
    pytest.importorskip("websocket")
    from test_navigateur import CHROME, _Navigateur, _port_libre
    if CHROME is None or not (RACINE / "web/client/dist/index.html").exists():
        pytest.skip("navigateur absent, ou client pas construit")
    nav = _Navigateur(_port_libre())
    nav.adresse = lancer()
    nav.cdp("Page.addScriptToEvaluateOnNewDocument", source="window.__erreurs = []; addEventListener('error', e => "
            "__erreurs.push(e.message)); addEventListener('unhandledrejection', e => __erreurs.push(String(e.reason)));")
    yield nav
    nav.fermer()


def test_le_parcours_entier_dans_un_navigateur(navigateur):
    from web.tests.test_client import attendre, ecran, remplir
    nav, boite = navigateur, Navigateur(navigateur.adresse)
    bouton = lambda t: f"[...document.querySelectorAll('button')].find(b => b.textContent.trim() === {json.dumps(t)}).click()"  # noqa: E731
    ecran(nav, 390, 844)
    nav.cdp("Page.navigate", url=nav.adresse)
    attendre(nav, "!!document.querySelector('#identifiant')", "la connexion")
    assert not nav.js("document.body.innerText.includes('demo')"), "aucune trace de la demonstration"
    nav.js(bouton("Recevoir un code par email"))
    attendre(nav, "document.querySelector('#erreur').textContent.includes('identifiant')", "il manque qui")
    remplir(nav, "#identifiant", EMAIL)
    nav.js(bouton("Recevoir un code par email"))
    attendre(nav, "!!document.querySelector('#code')", "l'etape du code")
    assert nav.js("document.activeElement.id") == "code" and nav.js("document.querySelector('#code').autocomplete") == "one-time-code"
    code = boite.codes(EMAIL)[-1]
    remplir(nav, "#code", "000000" if code != "000000" else "111111")
    attendre(nav, "document.querySelector('#erreur').textContent.includes('pas le bon')", "un mauvais code")
    remplir(nav, "#code", code)  # le sixieme chiffre suffit, aucun bouton
    attendre(nav, "!!document.querySelector('#neuf')", "choisir un mot de passe")
    remplir(nav, "#neuf", "court")
    attendre(nav, "document.querySelector('#dit').textContent === 'Encore 7 caractères'", "le compte")
    remplir(nav, "#neuf", BON)
    nav.js(bouton("Enregistrer et entrer"))
    attendre(nav, "!!document.querySelector('.k4')", "le tableau de bord")
    # Mon compte, depuis le menu du telephone.
    nav.js("document.querySelector('.pouce button').click()")
    attendre(nav, "!!document.querySelector('dialog .reg')", "le menu")
    nav.js("[...document.querySelectorAll('dialog .reg')].find(b => b.textContent.startsWith('Mon compte')).click()")
    attendre(nav, "document.querySelector('dialog')?.innerText.includes('Appareils connectés')", "mon compte")
    vu = nav.js("document.querySelector('dialog').innerText")
    assert "camille" in vu and "ca•••@exemple.fr" in vu and EMAIL not in vu and "cet appareil" in vu and "Changé le" in vu
    assert nav.js("document.documentElement.scrollWidth") <= 390
    boite.entrer()  # un second appareil
    nav.js("document.querySelector('dialog .x').click()")
    attendre(nav, "!document.querySelector('dialog')", "refermee")
    ecran(nav, 1440, 900)
    nav.js("document.querySelector('.bank').click()")
    attendre(nav, "!!document.querySelector('.regle')", "les reglages")
    nav.js("[...document.querySelectorAll('.regle .reg')].find(b => b.textContent.startsWith('Mon compte')).click()")
    attendre(nav, "document.querySelectorAll('dialog li').length === 2", "deux appareils")
    nav.js("document.querySelector('dialog li button').click()")
    attendre(nav, "document.querySelectorAll('dialog li').length === 1", "un seul")
    assert boite("/api/suivi")[0] == 401
    # Changer, juste apres le code : l'actuel ne se demande pas ; plus tard, si.
    coffre(nav.adresse, "UPDATE sessions SET frais = 0")
    nav.js("document.querySelector('dialog .x').click()")
    attendre(nav, "!document.querySelector('dialog')", "refermee")
    nav.js("document.querySelector('.bank').click()")
    attendre(nav, "!!document.querySelector('.regle')", "les reglages")
    nav.js("[...document.querySelectorAll('.regle .reg')].find(b => b.textContent.startsWith('Mon compte')).click()")
    attendre(nav, "!!document.querySelector('dialog .l .bt')", "le bouton")
    nav.js(bouton("Changer"))
    attendre(nav, "!!document.querySelector('#vieux')", "l'actuel")
    remplir(nav, "#vieux", "faux")
    remplir(nav, "#neuf", "encore une autre phrase")
    nav.js(bouton("Enregistrer"))
    attendre(nav, "document.querySelector('#dit').textContent.includes('actuel')", "refuse")
    remplir(nav, "#vieux", BON)
    nav.js(bouton("Enregistrer"))
    attendre(nav, "document.querySelector('dialog').innerText.includes('Tes autres appareils')", "change")
    # Sortir, puis revenir : meme appareil, le mot de passe suffit.
    nav.js("document.querySelector('dialog .x').click()")
    attendre(nav, "!document.querySelector('dialog')", "refermee")
    nav.js("document.querySelector('.bank').click()")
    attendre(nav, "!!document.querySelector('.regle')", "les reglages")
    nav.js("[...document.querySelectorAll('.regle .reg')].find(b => b.textContent.startsWith('Se déconnecter')).click()")
    attendre(nav, "!!document.querySelector('#identifiant')", "dehors")
    remplir(nav, "#identifiant", NOM)
    remplir(nav, "#passe", "encore une autre phrase")
    nav.js("document.querySelector('form').requestSubmit()")
    attendre(nav, "!!document.querySelector('.k4')", "sans code")
    assert nav.js("__erreurs") == []
