"""Une couleur, un sens ; et tout se lit.

Les couleurs vivent dans `style.css`, nulle part ailleurs. On mesure comme l'oeil :
ecart OKLab (x100) entre deux teintes, contraste WCAG d'un texte sur son fond.
"""
import itertools
import re
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "client" / "src"
CSS = (SRC / "style.css").read_text(encoding="utf-8")
J = dict(re.findall(r"--([\w-]+): (#[0-9a-f]{6})", CSS))
SENS = ("vert", "rouge", "ambre", "bleu", "atp", "wta", "dbl")
FONDS = ("fond", "menu", "carte", "choix", "leve", "survol")
FICHIERS = sorted(SRC.rglob("*.svelte")) + sorted((SRC / "lib").glob("*.js"))


def lin(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v]


def lab(rvb):
    r, g, b = rvb
    l, m, s = (.4122214708 * r + .5363325363 * g + .0514459929 * b) ** (1 / 3), \
              (.2119034982 * r + .6806995451 * g + .1073969566 * b) ** (1 / 3), \
              (.0883024619 * r + .2817188376 * g + .6299787005 * b) ** (1 / 3)
    return (.2104542553 * l + .793617785 * m - .0040720468 * s, 1.9779984951 * l - 2.428592205 * m + .4505937099 * s,
            .0259040371 * l + .7827717662 * m - .808675766 * s)


def daltonien(rvb):
    """Le vert mal vu (deuteranopie, Machado 2009) : le cas le plus courant."""
    r, g, b = rvb
    M = ((.367322, .860646, -.227968), (.280085, .672501, .047413), (-.01182, .04294, .968881))
    return [min(1, max(0, a * r + c * g + d * b)) for a, c, d in M]


def ecart(a, b, vue=lambda x: x):
    return 100 * sum((x - y) ** 2 for x, y in zip(lab(vue(lin(a))), lab(vue(lin(b))), strict=True)) ** .5


def contraste(a, b):
    x, y = sorted((.2126 * r + .7152 * g + .0722 * b for r, g, b in (lin(a), lin(b))), reverse=True)
    return (x + .05) / (y + .05)


@pytest.mark.parametrize("a,b", itertools.combinations(SENS, 2))
def test_deux_sens_ne_se_confondent_pas(a, b):
    """Doubles et ATP etaient a 10,5 ; WTA et « perdu », a 9,6."""
    assert ecart(J[a], J[b]) >= 15, round(ecart(J[a], J[b]), 1)


def test_gagne_et_perdu_se_distinguent_pour_un_daltonien():
    assert ecart(J["vert"], J["rouge"], daltonien) >= 8


@pytest.mark.parametrize("fond", FONDS)
def test_tout_texte_se_lit_sur_tout_fond(fond):
    for t in ("encre", "e2", "e3", "balle", "bleu-clair", *SENS):
        assert contraste(J[t], J[fond]) >= 4.5, (t, fond, round(contraste(J[t], J[fond]), 2))
    assert contraste(J["e2"], J["carte"]) >= 7, "le texte courant, avec de la marge"


def test_la_bulle_claire_se_lit_aussi():
    for t in ("b-encre", "b-e2", "b-vert", "b-rouge"):
        assert contraste(J[t], J["b-fond"]) >= 4.5, t


@pytest.mark.parametrize("f", FICHIERS, ids=lambda f: f.name)
def test_aucune_couleur_hors_du_socle(f):
    s = re.sub(r'href="#[^"]*"|\{#\w+', "", f.read_text(encoding="utf-8"))
    dures = re.findall(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b(?=[;\s])|rgba?\([^)]*\)", s)
    assert dures == [], "une couleur se prend dans style.css"


def test_peu_de_tailles_et_peu_d_arrondis():
    """Il y avait seize tailles de texte et vingt arrondis."""
    tout = CSS + "".join(f.read_text(encoding="utf-8") for f in FICHIERS)
    assert {float(x) for x in re.findall(r"font-size: ([\d.]+)px", tout)} <= {13, 15, 16, 17, 20, 24, 30, 40}
    ronds = {float(x) for bloc in re.findall(r"border-radius: ([^;}]+)", tout) for x in re.findall(r"([\d.]+)px", bloc)}
    assert ronds <= {5, 9, 14, 20, 99}, ronds


def test_aucun_degrade():
    """Des aplats. Un seul motif admis : le trait du zero, un pixel net au milieu d'une barre."""
    for f in [SRC / "style.css", *FICHIERS]:
        for g in re.findall(r"(?:linear|radial|conic)-gradient\([^;]*", f.read_text(encoding="utf-8")):
            assert "calc(50% - 0.5px), var(--zero) 0 calc(50% + 0.5px)" in g, (f.name, g[:80])


@pytest.mark.parametrize("terrain", ["s-dur", "s-terre", "s-gazon", "leve2"])
def test_l_affiche_se_lit_sur_chaque_terrain(terrain):
    """Le nom du perdant et ses sets sont a 74 % : c'est ce melange qu'on mesure."""
    fond, encre = ([int(J[x][i:i + 2], 16) for i in (1, 3, 5)] for x in (terrain, "encre"))
    pale = "#" + "".join(f"{round(e * .74 + f * .26):02x}" for e, f in zip(encre, fond))
    for texte in (J["encre"], J["balle"], pale):
        assert contraste(texte, J[terrain]) >= 4.5, (terrain, texte, round(contraste(texte, J[terrain]), 2))
