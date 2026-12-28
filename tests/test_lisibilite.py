"""Ce qui s'ecrit doit se lire : les deux themes, tous les fonds du site.

Les seuils sont ceux des regles d'accessibilite du web (WCAG AA) : 4,5:1 pour
du texte, 3:1 pour un grand chiffre ou un trait qui porte une donnee. Un effet
de lumiere ne peut pas les faire baisser sans que ces tests le disent.
"""
import re
from pathlib import Path

import pytest

import detail_match
import flux_continu
import liste_dense
from apparence.feuille import feuille
from apparence.jetons import CLAIR, SOMBRE, TERRAINS

RACINE = Path(__file__).resolve().parent.parent
FONDS = ("fond", "carte", "creux")
TEXTES = ("encre", "encre2", "encre3", "gain_texte", "perte_texte", "alerte_texte", "accent",
          "back", "lay", "atp", "wta", "perime")
THEMES = [pytest.param(j, id=j["nom"]) for j in (SOMBRE, CLAIR)]


def _luminance(h):
    c = [int(h.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    r, v, b = (x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c)
    return .2126 * r + .7152 * v + .0722 * b


def contraste(a, b):
    x, y = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (x + .05) / (y + .05)


@pytest.mark.parametrize("j", THEMES)
@pytest.mark.parametrize("texte", TEXTES)
def test_un_texte_tient_sur_TOUS_les_fonds(j, texte):
    for fond in FONDS:
        assert contraste(j[texte], j[fond]) >= 4.5, (texte, fond)


@pytest.mark.parametrize("j", THEMES)
def test_ce_qui_s_ecrit_sur_un_aplat_se_lit(j):
    assert contraste(j["sur_accent"], j["accent"]) >= 4.5
    # Notre joueur : bleu nuit sur jaune de balle, dans les deux themes.
    assert contraste("#0C1C40", j["balle"]) >= 4.5


@pytest.mark.parametrize("terrain", TERRAINS)
def test_on_ecrit_en_blanc_sur_CHAQUE_surface(terrain):
    assert contraste("#FFFFFF", TERRAINS[terrain]) >= 4.5
    assert contraste(SOMBRE["balle"], TERRAINS[terrain]) >= 3, "la balle au bout de la courbe"


@pytest.mark.parametrize("j", THEMES)
def test_gain_et_perte_se_voient_en_aplat(j):
    for sens in ("gain", "perte", "alerte"):
        assert contraste(j[sens], j["fond"]) >= 3, sens


@pytest.mark.parametrize("j", THEMES)
def test_une_courbe_de_cotes_se_voit(j):
    for _, _, jeton, _ in detail_match.SERIES:
        assert contraste(j[jeton], j["carte"]) >= 3, jeton


FEUILLES = {"commune": feuille(), "liste": liste_dense.CSS, "position": detail_match.CSS_PARIS,
            "flux": Path(flux_continu.__file__).read_text(encoding="utf-8")}


@pytest.mark.parametrize("nom", FEUILLES)
def test_aucun_texte_sous_treize_pixels(nom):
    """Le site compte 15 px pour 1 rem : .87rem = 13 px. En dessous, il ne reste
    que des SIGNES qui doublent autre chose (fleches, « b » et « l »)."""
    for regle in re.findall(r"[^{}]*\{[^{}]*\}", FEUILLES[nom]):
        for taille in re.findall(r"font-size:\s*(\d*\.?\d+)rem", regle):
            if float(taille) < .87:
                # Sous 380 px de large, 1 rem vaut 16 px : .82rem fait 13 px.
                etroit = float(taille) >= .82 and "stPageLink-NavLink" in regle
                assert "content:" in regle or etroit, regle.strip()[:160]


@pytest.mark.parametrize("nom", ["commune", "liste", "position"])
def test_aucun_chevron_dans_une_feuille(nom):
    """Le filtre de securite de Streamlit JETTE toute la feuille des qu'elle en
    contient un (`syntax:"<length>"`) : le site s'affiche alors nu."""
    dedans = FEUILLES[nom].strip().removeprefix("<style>").removesuffix("</style>")
    assert "<" not in dedans


@pytest.mark.parametrize("nom", FEUILLES)
def test_un_texte_ne_s_attenue_pas_par_transparence(nom):
    """`opacity` sur du texte donne un contraste que personne n'a calcule, et
    qui change avec le fond. Un texte second plan prend `--encre2`."""
    for regle in re.findall(r"([^{}]*)\{([^{}]*)\}", FEUILLES[nom]):
        assert not ("font-size" in regle[1] and re.search(r"(?<![-\w])opacity:\s*0?\.\d", regle[1])), regle


def test_le_film_ne_dessine_rien_qui_ressemble_a_une_donnee():
    film = (RACINE / "apparence" / "court.html").read_text(encoding="utf-8")
    assert film.count("chemin('c', e)") == 1, "UN trait : un reflet sous le zero se lit comme une perte"
    assert "tirets" in film, "les pointilles ont une legende"


_SOURCES = [*RACINE.glob("*.py"), *(RACINE / "vues").glob("*.py"),
            *(RACINE / "ecrans").glob("*.py"), *(RACINE / "apparence").glob("*.*")]


def test_un_court_est_PEINT_ni_lueur_ni_degrade():
    """Le parti pris de la maison. Ces effets-la font ressembler le site a tous
    les autres ; un seul degrade reste, celui qui estompe une liste qui defile
    (un masque) et la piste du film (des aplats bout a bout)."""
    dessin = feuille() + (RACINE / "apparence" / "court.html").read_text(encoding="utf-8")
    for interdit in ("radial-gradient", "text-shadow", "drop-shadow", "backdrop-filter",
                     "background-clip", "shadowBlur", "createLinearGradient"):
        assert interdit not in dessin, interdit
    hors_masque = [m for m in re.findall(r"[-\w]*:?[^;{}]*linear-gradient", dessin)
                   if "mask" not in m and "--piste" not in m]
    assert hors_masque == []


def test_aucun_emoji_a_l_ecran():
    """Un emoji change de dessin d'un telephone a l'autre et jure avec le reste.
    Les commentaires, eux, disent ce qu'ils veulent."""
    emoji = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u25CF\u26AA]")
    fautes = [f"{f.name}:{n}" for f in _SOURCES if f.suffix in (".py", ".html")
              for n, ligne in enumerate(f.read_text(encoding="utf-8").splitlines(), 1)
              if emoji.search(ligne.split("#")[0])]
    assert fautes == []
