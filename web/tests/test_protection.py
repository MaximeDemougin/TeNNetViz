"""Les fichiers nginx de `web/deploiement`, tels quels, devant le vrai serveur.

Ce qu'ils promettent : un inconnu ne fait travailler ni Python ni la base.
"""

import json
import os
import shutil
import subprocess
import time
import urllib.error
import urllib.request

import pytest

os.environ["TENNETVIZ_DEMO"] = "1"
import web.serveur  # noqa: E402,F401
from web.tests.base_mysql import disponible  # noqa: E402
from web.tests.test_vraie_base import RACINE, Adresse, Navigateur, lancer, mysql  # noqa: E402,F401

pytestmark = pytest.mark.skipif(not (disponible() and shutil.which("nginx")), reason="nginx ou mysqld absent")


@pytest.fixture
def devant(lancer, tmp_path):
    """Le site derriere nginx. Rend (adresse publique, adresse directe, couper)."""
    import socket
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    ici = lancer()
    lire = lambda f: (RACINE / "web/deploiement" / f).read_text(encoding="utf-8")  # noqa: E731
    limites = lire("nginx-limites.conf").replace("/var/cache/nginx/tennetviz", str(tmp_path / "cache"))
    site = lire("nginx-site.conf").replace("/var/log/nginx", str(tmp_path)).replace("127.0.0.1:8700", ici.split("//")[1])
    # Le test joue plusieurs visiteurs depuis une seule machine : nginx les croit sur parole.
    conf = (f"pid {tmp_path}/pid; error_log {tmp_path}/e.log; events {{}}\nhttp {{ set_real_ip_from 127.0.0.1; real_ip_header X-Visiteur;\n"
            f"{limites}\nserver {{ listen {port}; server_name site;\n{site}\n}} }}")
    (tmp_path / "n.conf").write_text(("user root;" if os.geteuid() == 0 else "") + conf)
    p = subprocess.Popen(["nginx", "-c", str(tmp_path / "n.conf"), "-g", "daemon off;"], stderr=subprocess.PIPE, text=True)
    for _ in range(80):
        assert p.poll() is None, p.stderr.read()
        try:
            socket.create_connection(("127.0.0.1", port), 0.2).close()
            break
        except OSError:
            time.sleep(0.1)
    public = Adresse(f"http://127.0.0.1:{port}")
    public.boite, public.coffre = ici.boite, ici.coffre
    yield public, ici
    p.terminate()
    p.wait(10)


class Visiteur(Navigateur):
    def __call__(self, chemin, corps=None, **e):
        return super().__call__(chemin, corps, **{"X-Visiteur": self.ip, **e})


def _tete(adresse, chemin, **entetes):
    try:
        with urllib.request.urlopen(urllib.request.Request(adresse + chemin, headers=entetes), timeout=10) as r:
            return r.status, {k.lower(): v for k, v in r.headers.items()}, r.read()
    except urllib.error.HTTPError as e:
        return e.code, {k.lower(): v for k, v in e.headers.items()}, e.read()


def test_un_inconnu_ne_derange_ni_Python_ni_la_base(devant):
    public, ici = devant
    direct = Navigateur(ici)("/api/session")
    assert Visiteur(public)("/api/session") == direct, "nginx repond ce que le site aurait repondu"
    assert _tete(public, "/")[0] == 200
    journal = lambda: open(ici.journal).read().count("HTTP/1.1")  # noqa: E731
    n = journal()
    for i in range(30):
        for c in ("/api/paris", "/api/suivi?vite=1", "/api/session", "/", "/wp-login.php", f"/x{i}?y={i}"):
            assert _tete(public, c, **{"X-Visiteur": f"203.0.113.{i}"})[0] in (200, 401, 404)
    assert journal() - n <= 2, "cent quatre-vingts demandes, et le site n'en a presque rien vu"


def test_dedans_rien_ne_change(devant):
    public, _ = devant
    moi = Visiteur(public)
    moi.entrer()
    for a in ("suivi", "paris", "direct", "sante", "compte", "cotes", "collecte"):
        assert moi(f"/api/{a}")[0] == 200, a
    statut, tetes, corps = _tete(public, "/")
    assert "default-src 'self'" in tetes["content-security-policy"] and tetes["cache-control"] == "no-cache"
    import re
    for f in re.findall(r"(?:assets|polices)/[\w.-]+", corps.decode()):
        assert _tete(public, "/" + f)[0] == 200, f
    for f in ("logo.svg", "manifest.webmanifest", "robots.txt", "icone-180.png", "icone-512-pleine.png"):
        assert _tete(public, "/" + f)[0] == 200, f


def test_a_la_porte_on_attend_mais_pas_celui_qui_est_deja_venu(devant):
    public, _ = devant
    moi = Visiteur(public)
    moi.entrer()
    robot = Visiteur(public, "203.0.113.7")
    vus = [robot("/api/connexion", {"identifiant": "camille", "passe": "x" * 12}) for _ in range(14)]
    assert vus[-1][0] == 429 and "Réessaie" in vus[-1][1]["detail"]
    # Beaucoup d'adresses a la fois : la porte se ferme aux inconnus...
    vus = [Visiteur(public, f"198.18.{i // 200}.{i % 200}")("/api/connexion/code", {"identifiant": f"x{i}"})[0] for i in range(60)]
    assert vus.count(429) > 20
    # ... et ni une session ouverte, ni un appareil connu n'en souffrent.
    assert moi("/api/suivi")[0] == 200
    moi("/api/deconnexion", {})
    assert moi("/api/connexion", {"identifiant": "camille", "passe": "faux mot"})[0] == 401, "refuse, mais entendu"


def test_la_page_reste_quand_le_site_redemarre(devant):
    public, ici = devant
    assert _tete(public, "/")[0] == 200
    import signal
    port = ici.rsplit(":", 1)[1]
    for pid in subprocess.run(["pgrep", "-f", f"uvicorn.*--port {port}"], capture_output=True, text=True).stdout.split():
        os.kill(int(pid), signal.SIGTERM)  # celui de ce test, et lui seul : le port est a lui
    time.sleep(1.5)
    assert _tete(public, "/")[0] == 200 and b"attente" in _tete(public, "/")[2]
    assert _tete(public, "/api/paris")[0] == 401


def test_l_application_plafonne_seule_les_mots_de_passe(lancer):
    """Meme sans nginx, et meme de partout a la fois."""
    ici = lancer()
    moi = Navigateur(ici)
    moi.entrer()
    vus = [Navigateur(ici, f"198.18.0.{i}")("/api/connexion", {"identifiant": f"x{i}", "passe": "y" * 12})[1]["detail"] for i in range(66)]
    assert "Trop d'essais" in vus[-1] and "incorrect" in vus[0]
    assert "incorrect" in moi("/api/connexion", {"identifiant": "camille", "passe": "faux mot"})[1]["detail"]
