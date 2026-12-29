import datetime as dt
import gzip
import sqlite3

import pytest

from web import sauvegarde


def test_la_copie_contient_ce_que_le_site_vient_d_ecrire(tmp_path):
    s = tmp_path / "caisse.db"
    c = sqlite3.connect(s)
    c.execute("PRAGMA journal_mode=WAL")
    for t in sauvegarde.TABLES:
        c.execute(f"CREATE TABLE {t} (x)")
    c.execute("INSERT INTO frais VALUES (12.5)")
    c.commit()  # toujours ouvert : la ligne est encore dans le journal
    f = sauvegarde.copier(s, tmp_path / "copies", dt.date(2026, 12, 29))
    (tmp_path / "relu.db").write_bytes(gzip.decompress(f.read_bytes()))
    assert sqlite3.connect(tmp_path / "relu.db").execute("SELECT x FROM frais").fetchall() == [(12.5,)]
    assert f.stat().st_mode & 0o077 == 0 and [x.name for x in f.parent.iterdir()] == ["caisse-2026-12-29.db.gz"]


def test_sans_fichier_on_echoue(tmp_path):
    with pytest.raises(sqlite3.Error):
        sauvegarde.copier(tmp_path / "rien.db", tmp_path / "copies", dt.date(2026, 12, 29))


def test_on_garde_soixante_jours_et_chaque_premier_du_mois():
    noms = ["caisse-2026-12-28.db.gz", "caisse-2026-10-30.db.gz", "caisse-2026-10-29.db.gz", "caisse-2026-01-01.db.gz", "autre.gz"]
    assert sauvegarde.perimees(noms, dt.date(2026, 12, 29)) == ["caisse-2026-10-29.db.gz"]
