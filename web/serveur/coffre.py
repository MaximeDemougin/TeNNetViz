"""Ce que le site retient des personnes : mots de passe, appareils, sessions.

Un fichier SQLite a cote, jamais la base des paris : le site n'y ecrit pas. Rien
de lisible dedans -- les mots de passe passent par scrypt, les jetons et les
codes par une empreinte. Le perdre n'est pas grave : chacun rentre par un code
recu par email, et choisit un nouveau mot de passe.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import sqlite3
import threading
import time
from pathlib import Path

from demo import active as demo_active

#: 16 Mo et un sixieme de seconde par essai : rien pour une personne, beaucoup
#: pour qui en essaierait des millions.
_N, _R, _P = 2**14, 8, 5
_UN_A_LA_FOIS = threading.BoundedSemaphore(2)

_TABLES = """
CREATE TABLE IF NOT EXISTS passes (compte INTEGER PRIMARY KEY, passe TEXT NOT NULL, change_le REAL NOT NULL);
CREATE TABLE IF NOT EXISTS appareils (cle TEXT, compte INTEGER, id TEXT UNIQUE, nom TEXT, cree REAL, vu REAL, PRIMARY KEY (cle, compte));
CREATE TABLE IF NOT EXISTS sessions (cle TEXT PRIMARY KEY, compte INTEGER, appareil TEXT, cree REAL, frais REAL);
CREATE TABLE IF NOT EXISTS codes (cle TEXT PRIMARY KEY, pour TEXT, compte INTEGER, code TEXT, essais INTEGER, cree REAL, fin REAL);
"""


class Occupe(Exception):
    """Trop de mots de passe a verifier en meme temps."""


def empreinte(x: str) -> str:
    return hashlib.sha256(x.encode()).hexdigest()


def jeton() -> str:
    return secrets.token_urlsafe(32)


# ── Les mots de passe ─────────────────────────────────────────────────


def _scrypt(passe: str, sel: bytes, n: int, r: int, p: int) -> bytes:
    if not _UN_A_LA_FOIS.acquire(timeout=5):
        raise Occupe
    try:
        return hashlib.scrypt(passe.encode(), salt=sel, n=n, r=r, p=p, maxmem=64 * 2**20, dklen=32)
    finally:
        _UN_A_LA_FOIS.release()


def hacher(passe: str) -> str:
    sel = secrets.token_bytes(16)
    return f"scrypt${_N}${_R}${_P}${sel.hex()}${_scrypt(passe, sel, _N, _R, _P).hex()}"


_PERSONNE = hacher(secrets.token_urlsafe(24))


def juste(passe: str, garde: str | None) -> bool:
    """Sans compte ou sans mot de passe, le MEME calcul se fait quand meme : la
    duree de la reponse ne dit pas qui existe."""
    _, n, r, p, sel, h = (garde or _PERSONNE).split("$")
    bon = hmac.compare_digest(_scrypt(passe, bytes.fromhex(sel), int(n), int(r), int(p)).hex(), h)
    return bon and garde is not None


# ── Le fichier ────────────────────────────────────────────────────────


def chemin() -> str:
    if demo_active():
        return ":memory:"
    return os.getenv("TENNETVIZ_COFFRE") or str(Path.home() / ".local" / "share" / "tennetviz" / "coffre.db")


class Coffre:
    def __init__(self, ou: str):
        if ou != ":memory:":
            f = Path(ou)
            f.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            os.close(os.open(f, os.O_CREAT | os.O_RDWR, 0o600))
            os.chmod(f, 0o600)
        self._c = sqlite3.connect(ou, check_same_thread=False, isolation_level=None, timeout=10)
        self._c.row_factory = sqlite3.Row
        self._v = threading.RLock()
        if ou != ":memory:":
            self._c.execute("PRAGMA journal_mode=WAL")
        self._c.executescript(_TABLES)

    def __call__(self, sql: str, *p) -> list[sqlite3.Row]:
        with self._v:
            return self._c.execute(sql, p).fetchall()

    # mots de passe
    def passe(self, compte: int) -> sqlite3.Row | None:
        r = self("SELECT passe, change_le FROM passes WHERE compte = ?", compte)
        return r[0] if r else None

    def poser_passe(self, compte: int, passe: str) -> None:
        self("INSERT OR REPLACE INTO passes VALUES (?, ?, ?)", compte, hacher(passe), time.time())

    # appareils
    def connu(self, appareil: str | None, compte: int, duree: float) -> bool:
        return bool(appareil) and bool(self("SELECT 1 FROM appareils WHERE cle = ? AND compte = ? AND vu > ?",
                                            empreinte(appareil), compte, time.time() - duree))

    def deja_venu(self, appareil: str | None, duree: float) -> bool:
        """Pour un compte ou un autre : de quoi le distinguer d'un inconnu."""
        return bool(appareil) and bool(self("SELECT 1 FROM appareils WHERE cle = ? AND vu > ?", empreinte(appareil), time.time() - duree))

    def retenir(self, appareil: str, compte: int, nom: str) -> None:
        m = time.time()
        self("INSERT INTO appareils VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT (cle, compte) DO UPDATE SET nom = excluded.nom, "
             "vu = excluded.vu", empreinte(appareil), compte, secrets.token_hex(8), nom, m, m)

    def appareils(self, compte: int) -> list[sqlite3.Row]:
        """Ceux d'ou l'on est connecte en ce moment."""
        return self("SELECT a.* FROM appareils a WHERE a.compte = ? AND EXISTS (SELECT 1 FROM sessions s WHERE "
                    "s.appareil = a.cle AND s.compte = a.compte) ORDER BY a.vu DESC", compte)

    def oublier(self, compte: int, ident: str | None = None, sauf: str | None = None) -> None:
        """Ferme les sessions d'un appareil (`ident`), ou de tous sauf un ; il
        faudra un code pour y revenir."""
        cles = [r["cle"] for r in self("SELECT cle, id FROM appareils WHERE compte = ?", compte)
                if (r["id"] == ident if ident else r["cle"] != sauf)]
        for c in cles:
            self("DELETE FROM sessions WHERE compte = ? AND appareil = ?", compte, c)
            self("DELETE FROM appareils WHERE compte = ? AND cle = ?", compte, c)

    # sessions
    def ouvrir(self, compte: int, appareil: str, frais: float) -> str:
        j = jeton()
        self("INSERT INTO sessions VALUES (?, ?, ?, ?, ?)", empreinte(j), compte, empreinte(appareil), time.time(), frais)
        return j

    def session(self, j: str, duree: float) -> sqlite3.Row | None:
        r = self("SELECT * FROM sessions WHERE cle = ? AND cree > ?", empreinte(j), time.time() - duree)
        if not r:
            return None
        m = time.time()  # « vu a » n'a pas besoin de la seconde : une ecriture par dix minutes
        self("UPDATE appareils SET vu = ? WHERE cle = ? AND compte = ? AND vu < ?", m, r[0]["appareil"], r[0]["compte"], m - 600)
        return r[0]

    def fermer(self, j: str) -> None:
        self("DELETE FROM sessions WHERE cle = ?", empreinte(j))

    def balayer(self, session: float, appareil: float) -> None:
        m = time.time()
        self("DELETE FROM sessions WHERE cree < ?", m - session)
        self("DELETE FROM appareils WHERE vu < ?", m - appareil)
        self("DELETE FROM codes WHERE cree < ?", m - 86400)


_ouvert: dict[str, Coffre] = {}
_verrou = threading.Lock()


def coffre() -> Coffre:
    ou = chemin()
    with _verrou:
        if ou not in _ouvert:
            _ouvert[ou] = Coffre(ou)
        return _ouvert[ou]
