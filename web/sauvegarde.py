"""La copie de chaque nuit : le bilan (`caisse.db`), sur ce disque ET sur une autre machine.

    python -I web/sauvegarde.py DOSSIER [utilisateur@machine CLE_SSH]

Copie coherente meme si le site ecrit, relue avant d'etre gardee, comparee apres
l'envoi. On garde soixante jours, et le premier de chaque mois pour toujours. Un
code different de 0 dit qu'il manque une copie : a confier a ce qui surveille les
taches. Aucun montant n'est affiche. `coffre.db` n'est pas copie : le perdre
n'est pas grave, et des mots de passe n'ont pas a voyager.

Rendre une copie : arreter le site, `gunzip -c caisse-AAAA-MM-JJ.db.gz > caisse.db`,
retirer `caisse.db-wal` et `caisse.db-shm`, relancer.
"""

import datetime as dt
import gzip
import hashlib
import os
import re
import shlex
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

JOURS = 60
TABLES = ("soldes", "corrections", "frais", "notes")


def copier(source: Path, dossier: Path, jour: dt.date) -> Path:
    dossier.mkdir(parents=True, exist_ok=True, mode=0o700)
    sortie = dossier / f"caisse-{jour}.db.gz"
    with tempfile.TemporaryDirectory(dir=dossier) as t:
        brut, serre = Path(t) / "caisse.db", Path(t) / "caisse.db.gz"
        a, b = sqlite3.connect(f"file:{source}?mode=ro", uri=True), sqlite3.connect(brut)
        a.backup(b)
        a.close(), b.close()
        serre.write_bytes(gzip.compress(brut.read_bytes()))
        # On relit CE QUI EST GARDE, pas ce qu'on croit avoir ecrit.
        brut.write_bytes(gzip.decompress(serre.read_bytes()))
        c = sqlite3.connect(brut)
        assert c.execute("PRAGMA integrity_check").fetchone()[0] == "ok", "copie abimee"
        print("copie :", ", ".join(f"{n} {c.execute(f'SELECT COUNT(*) FROM {n}').fetchone()[0]}" for n in TABLES))
        c.close()
        serre.chmod(0o600)
        serre.replace(sortie)
    return sortie


def perimees(noms, jour: dt.date) -> list[str]:
    vus = [(n, dt.date.fromisoformat(m[1])) for n in noms if (m := re.fullmatch(r"caisse-(\d{4}-\d\d-\d\d)\.db\.gz", n))]
    return sorted(n for n, j in vus if j.day != 1 and (jour - j).days > JOURS)


def envoyer(f: Path, machine: str, cle: str, jour: dt.date, ou: str = "sauvegardes-tennet/tennetviz") -> None:
    ssh = ["ssh", "-i", cle, "-o", "BatchMode=yes", "-o", "ConnectTimeout=20", machine]
    q, temp = shlex.quote(f"{ou}/{f.name}"), shlex.quote(f"{ou}/.{f.name}.part")
    r = subprocess.run([*ssh, f"umask 077; mkdir -p {ou} && cat > {temp} && mv {temp} {q} && sha256sum < {q} && ls {ou}"],
                       input=f.read_bytes(), capture_output=True, timeout=120)
    lignes = r.stdout.decode().splitlines()
    if r.returncode or not lignes or lignes[0].split()[0] != hashlib.sha256(f.read_bytes()).hexdigest():
        raise RuntimeError(f"envoi rate (code {r.returncode}) : {r.stderr.decode()[-200:]}")
    vieux = perimees(lignes[1:], jour)
    if vieux:
        subprocess.run([*ssh, "rm -f " + " ".join(shlex.quote(f"{ou}/{n}") for n in vieux)], check=True, timeout=60, stdin=subprocess.DEVNULL)
    print(f"envoyee et relue ; {len(lignes) - 1 - len(vieux)} copie(s) la-bas")


def main(args: list[str]) -> int:
    if len(args) not in (1, 3):
        print(__doc__)
        return 2
    source = Path(os.getenv("TENNETVIZ_CAISSE") or Path.home() / ".local/share/tennetviz/caisse.db")
    dossier, jour = Path(args[0]), dt.date.today()
    f = copier(source, dossier, jour)
    for n in perimees([x.name for x in dossier.iterdir()], jour):
        (dossier / n).unlink()
    if len(args) == 3:
        envoyer(f, args[1], args[2], jour)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
