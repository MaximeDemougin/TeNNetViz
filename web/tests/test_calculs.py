"""Les calculs du navigateur contre ceux de `calculs.py`, sur les memes paris.

Deux codes pour un seul chiffre finissent toujours par diverger, sans bruit :
ce test est la raison pour laquelle on s'autorise a en avoir deux.
"""

import json
import math
import os
import subprocess
from pathlib import Path

os.environ["TENNETVIZ_DEMO"] = "1"

import numpy as np
import pytest

from web.serveur import donnees  # avant `data` : il choisit son hote, sans Streamlit

import data
from calculs import (bande_du_hasard, creux, fiabilite, joueurs, lecture_du_hasard, notes_du_modele,
                     pour_le_modele, preparer, projection, segments, suites, synthese)

LIB = Path(__file__).resolve().parent.parent / "client" / "src" / "lib"
SCRIPT = """
import * as c from '%s/calculs.js';
import { readFileSync } from 'node:fs';
const { paris, unites } = JSON.parse(readFileSync(0, 'utf8')), d = c.lire(paris, unites), t = c.pourLeModele(d), dims = %s;
const { serie, ...creux } = c.creux(d);
console.log(JSON.stringify({ synthese: c.synthese(d), bande: c.bande(d), hasard: c.hasard(d), creux: { ...creux, somme: serie.reduce((a, b) => a + b, 0) },
  suites: c.suites(d), fiabilite: c.fiabilite(t), notes: c.notes(t), glissant: c.glissant(d, 50), croise: c.croiser(d, 'Compétition', 'Surface'), joueurs: c.joueurs(d).map(({ liste, ...j }) => j),
  projection: c.projection(d, { capital: 1000, part: 1, horizon: 300 }),
  segments: Object.fromEntries(dims.map((k) => [k, c.regrouper(d, k).map(({ liste, ...r }) => ({ ...r, ...c.fourchette(liste) }))])) }));
"""
#: Le nom d'ici -> celui de `calculs.py`.
DIMENSIONS = {"Compétition": "Circuit", "Surface": "Surface", "Cote": "Cote", "Marge": "Avantage estimé",
              "Tour": "Tour", "Type de tournoi": "Niveau", "Jour de la semaine": "Jour de la semaine"}


@pytest.fixture(scope="module", params=[("2026", False), ("2026", True), ("Toutes", False)],
                ids=["2026", "2026 en unites", "toutes"])
def deux(request):
    saison, unites = request.param
    entree = json.dumps({"paris": donnees.paris(1, saison), "unites": unites})
    r = subprocess.run(["node", "--input-type=module", "-e", SCRIPT % (LIB.as_uri(), json.dumps(list(DIMENSIONS)))],
                       input=entree, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[-800:]
    return preparer(data._prepare_bets_data_cached(1, True, saison), unites), json.loads(r.stdout), unites


def proche(a, b, tol=2e-3):
    return a == b or (a is not None and b is not None and math.isclose(a, b, rel_tol=1e-4, abs_tol=tol))


def test_les_notes_du_modele_au_complet(deux):
    d, js, _ = deux
    n = notes_du_modele(pour_le_modele(d))
    for ici, la in (("logloss", "logloss"), ("loglossMarche", "logloss_marche"), ("ece", "ece")):
        assert js["notes"][ici] == pytest.approx(n[la] * (100 if ici == "ece" else 1), abs=2e-3), ici


def test_le_rendement_glissant(deux):
    d, js, _ = deux
    attendu = (d["gain"].rolling(50).sum() / d["mise"].rolling(50).sum() * 100).dropna()
    assert len(js["glissant"]) == len(attendu)
    assert np.allclose([y for _, y in js["glissant"]], attendu, atol=1e-2)


def test_un_tableau_croise_retombe_sur_SES_totaux(deux):
    d, js, _ = deux
    c = js["croise"]
    for ligne in c["lignes"]:
        lui = d[d["Compétition"].str.upper() == ligne["nom"].upper()]
        assert sum(x["paris"] for x in ligne["cases"] if x) == len(lui) == ligne["paris"]
        for col, case in zip(c["colonnes"], ligne["cases"]):
            assert (case or {"gain": 0})["gain"] == pytest.approx(lui[lui["Surface"] == col["nom"]]["gain"].sum(), abs=2e-2)


def test_les_totaux(deux):
    d, js, _ = deux
    s = synthese(d)
    for ici, la in (("paris", "paris"), ("mise", "mise"), ("gain", "gain"), ("attendu", "attendu"),
                    ("gagnes", "gagnes"), ("roi", "roi"), ("roiAttendu", "roi_attendu"), ("taux", "taux")):
        assert proche(js["synthese"][ici], s[la], 0.05), ici


def test_la_part_du_hasard(deux):
    d, js, _ = deux
    b, h = bande_du_hasard(d), lecture_du_hasard(d)
    assert np.allclose(js["bande"], (b["haut"] - b["centre"]).to_numpy(), rtol=1e-3, atol=0.02)
    assert js["hasard"]["etat"] == h["etat"]
    assert proche(js["hasard"]["ecart"], h["ecart"], 0.06) and proche(js["hasard"]["chances"], h["chances"], 1e-3)


def test_les_baisses_et_les_suites(deux):
    d, js, _ = deux
    c, s = creux(d), suites(d)
    assert proche(js["creux"]["pire"], c["pire"], 0.05) and proche(js["creux"]["actuel"], c["actuel"], 0.05)
    assert proche(js["creux"]["somme"], float(c["serie"].sum()), 20)
    for cle in ("debut", "fond", "retour"):
        attendu = None if c[cle] is None else c[cle].timestamp() * 1000
        assert js["creux"][cle] == attendu, cle
    assert [x["longueur"] for x in js["suites"]] == s["longueur"].tolist()
    assert [x["gagnee"] for x in js["suites"]] == s["gagnee"].tolist()


@pytest.mark.parametrize("dimension", DIMENSIONS)
def test_chaque_decoupage_et_sa_fourchette(deux, dimension):
    d, js, _ = deux
    py, ici = segments(d, DIMENSIONS[dimension]).to_dict("records"), js["segments"][dimension]
    assert sorted(x["paris"] for x in ici) == sorted(x["paris"] for x in py)
    assert proche(sum(x["gain"] for x in ici), sum(x["gain"] for x in py), 0.1)
    par_nom = {x["nom"]: x for x in ici}
    for x in py:
        # Les tranches de marge n'ont pas le meme mot dans les deux sites.
        y = par_nom.get(x["categorie"]) or next(z for z in ici if z["paris"] == x["paris"])
        assert proche(y["roi"], x["roi"], 0.02) and y["matchs"] == x["matchs"], x["categorie"]
        if x["matchs"] < 30:
            assert y["verdict"] == "trop peu" and y["bas"] is None
            continue
        # Deux tirages au sort : proches, jamais identiques.
        large = x["haut"] - x["bas"]
        assert abs(y["bas"] - x["bas"]) < 0.12 * large and abs(y["haut"] - x["haut"]) < 0.12 * large, x["categorie"]


def test_le_modele(deux):
    d, js, _ = deux
    t = pour_le_modele(d)
    n, f = notes_du_modele(t), fiabilite(t)
    for ici, la in (("annonce", "annonce"), ("observe", "observe"), ("brier", "brier"), ("brierMarche", "brier_marche")):
        assert proche(js["notes"][ici], n[la]), ici
    assert js["notes"]["marche"] == n["contre_marche"] and js["notes"]["juste"] == n["annonce_juste"]
    assert [x["paris"] for x in js["fiabilite"]] == f["paris"].tolist()
    for cle in ("annonce", "observe", "bas", "haut"):
        assert np.allclose([x[cle] for x in js["fiabilite"]], f[cle], atol=1e-3), cle


def test_les_joueurs(deux):
    d, js, _ = deux
    py = joueurs(d)
    assert len(js["joueurs"]) == len(py)
    assert {x["nom"]: x["paris"] for x in js["joueurs"]} == dict(zip(py["joueur"], py["paris"]))
    gains = dict(zip(py["joueur"], py["gain"]))
    assert all(proche(x["gain"], gains[x["nom"]], 0.02) for x in js["joueurs"])


def test_la_projection(deux):
    d, js, _ = deux
    p, ici = projection(d, 1000.0, "fixe", 1.0, 600, 300, perte_max=50), js["projection"]
    assert ici["colonnes"][-1]["k"] == 300
    assert abs(ici["colonnes"][-1]["milieu"] / p["p50"][-1] - 1) < 0.08
    assert abs(ici["enPerte"] - p["en_perte"]) < 8 and abs(ici["baisse"] - p["baisse_mediane"]) < 3
