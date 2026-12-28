"""Le site entier, servi par un vrai Streamlit et lu par un vrai navigateur.

`AppTest` ne voit ni la feuille de style, ni la geometrie, ni les adresses.
Trois defauts reels de la refonte lui etaient invisibles :

- l'entete transparente de Streamlit, posee sur la barre du haut, prenait
  TOUS les clics du menu ;
- un lien direct ouvrait la page d'accueil au lieu de la page demandee ;
- changer de theme laissait la feuille sombre sur un fond devenu clair.
"""

import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

from test_navigateur import CHROME, RACINE, _Navigateur, _port_libre

pytestmark = pytest.mark.skipif(CHROME is None, reason="aucun navigateur installe")

LIEN = """(() => {
  const a = [...document.querySelectorAll('.st-key-barre_nav a')]
    .find(x => x.innerText.trim().startsWith(%r));
  if (!a) return null;
  const r = a.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2;
  const dessus = document.elementFromPoint(x, y);
  return {x, y, atteint: !!dessus && a.contains(dessus),
          dessus: dessus && (dessus.dataset.testid || dessus.className)};
})()"""


@pytest.fixture(scope="module")
def site():
    port = _port_libre()
    serveur = subprocess.Popen(
        [str(Path(sys.executable).parent / "streamlit"), "run", str(RACINE / "app.py"),
         "--server.port", str(port), "--server.headless", "true",
         "--server.fileWatcherType", "none"],
        cwd=RACINE, env={**os.environ, "TENNETVIZ_DEMO": "1", "TENNETVIZ_CADENCE": "8"},
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    nav = None
    try:
        for _ in range(80):
            try:
                urllib.request.urlopen(f"http://localhost:{port}/_stcore/health", timeout=1)
                break
            except Exception:
                time.sleep(0.25)
        else:
            pytest.skip("le serveur Streamlit n'a pas demarre")
        nav = _Navigateur(_port_libre())
        nav.adresse = f"http://localhost:{port}"
        nav.cdp("Emulation.setDeviceMetricsOverride", width=1440, height=900,
                deviceScaleFactor=1, mobile=False)
        yield nav
    finally:
        if nav is not None:
            nav.fermer()
        serveur.terminate()
        serveur.wait(timeout=15)


def _attendre(nav, condition, quoi, delai=20.0):
    fin = time.time() + delai
    while time.time() < fin:
        if nav.js(condition):
            return
        time.sleep(0.15)
    pytest.fail(f"jamais vu : {quoi} -- adresse {nav.js('location.href')}, "
                f"titre {nav.js('document.querySelector(`h1`)?.innerText')!r}")


def _titre(nav, texte):
    _attendre(nav, f"document.querySelector('h1')?.innerText.trim() === {texte!r}",
              f"le titre {texte!r}")


def _ouvrir(nav, chemin, titre=None):
    nav.cdp("Page.navigate", url=f"{nav.adresse}/{chemin}")
    _attendre(nav, "!!document.querySelector('.st-key-barre_nav a')", "la barre du haut")
    if titre:
        _titre(nav, titre)


# EN PREMIER : le lien direct ne se joue que sur un serveur qui n'a encore
# servi personne.
def test_un_lien_direct_ouvre_LA_page_demandee(site):
    _ouvrir(site, "performance?vue=risque", "Performance")
    _attendre(site, "document.body.innerText.includes('Pire baisse')", "la vue Risque")


@pytest.mark.parametrize("ancienne,titre,contenu", [
    ("calibration", "Performance", "Annoncé contre observé"),
    ("future_matchs", "Paris", "Meilleur avantage"),
    ("ws_odds_monitor", "Système", "Marchés suivis")])
def test_une_ancienne_adresse_mene_a_sa_nouvelle_place(site, ancienne, titre, contenu):
    _ouvrir(site, ancienne, titre)
    _attendre(site, f"document.body.innerText.includes({contenu!r})", contenu)


def test_chaque_entree_du_menu_REPOND_au_clic(site):
    _ouvrir(site, "")
    for libelle, titre in (("Performance", "Performance"), ("Système", "Système"),
                           ("Direct", "Direct"), ("Paris", "Paris")):
        # La barre se dessine lien par lien : on attend celui-ci.
        _attendre(site, LIEN % libelle, f"le lien {libelle}")
        # Et qu'il ne bouge plus : la police du logo arrive, et pousse le menu.
        lien = None
        while lien != (vu := site.js(LIEN % libelle)):
            lien = vu
            time.sleep(0.3)
        assert lien["atteint"], f"{libelle} : le clic tombe sur {lien['dessus']!r}"
        site.clic(lien["x"], lien["y"])
        _titre(site, titre)


def test_le_film_va_jusqu_au_bout_et_finit_sur_le_VRAI_total(site):
    """Le compteur du film s'anime : son dernier chiffre doit etre celui de la
    saison, au centime pres de ce qu'affiche l'accueil."""
    _ouvrir(site, "")
    _attendre(site, "!!document.querySelector('.tn-affiche .geant .tn-lu')", "le chiffre de tête")
    total = site.js("document.querySelector('.tn-affiche .geant .tn-lu').textContent")
    bouton = """(() => { const b = [...document.querySelectorAll('button')]
        .find(x => x.innerText.includes('Revivre la saison')); if (b) b.click(); return !!b; })()"""
    _attendre(site, bouton, "le bouton « Revivre la saison »")
    dans = "document.querySelector('.st-key-film iframe').contentWindow"
    _attendre(site, "!!document.querySelector('.st-key-film iframe')?.contentDocument"
                    "?.getElementById('total')?.textContent", "le film")
    debut = site.js(f"{dans}.document.getElementById('piste').value")
    time.sleep(1.5)
    assert float(site.js(f"{dans}.document.getElementById('piste').value")) > float(debut), \
        "le film doit partir tout seul"
    # On l'avance pres de la fin et on le laisse FINIR.
    site.js(f"{dans}.eval('p = 0.97')")
    _attendre(site, f"{dans}.document.getElementById('lire').textContent === 'Revoir'", "la fin")
    assert site.js(f"{dans}.document.getElementById('total').textContent") == total


def test_les_couleurs_suivent_le_theme_SANS_relancer_la_page(site):
    _ouvrir(site, "")
    _attendre(site, "!!document.querySelector('.tn-marque')", "la marque")
    fond = "getComputedStyle(document.querySelector('.tn-balle')).backgroundColor"
    vus = {}
    for theme in ("dark", "light"):
        site.js(f"document.querySelector('.stApp').style.colorScheme = '{theme}'")
        vus[theme] = site.js(fond)
    assert vus == {"dark": "rgb(221, 242, 71)", "light": "rgb(36, 89, 204)"}


@pytest.mark.parametrize("axe", ["Par date", "Par jour", "Par pari"])
def test_cliquer_la_courbe_ouvre_CE_match(site, axe):
    """Le clic selectionnait la courbe « Attendu », qui n'a pas de points : il
    ne se passait rien. Et le rang du point doit designer la bonne ligne."""
    _ouvrir(site, "performance?vue=courbe", "Performance")
    _attendre(site, "!!document.querySelector('.js-plotly-plot .scatterlayer path')", "la courbe")
    choisir = f"""(() => {{ const b = [...document.querySelectorAll('button')]
        .find(x => x.innerText.trim() === {axe!r}); if (b) b.click(); return !!b; }})()"""
    assert site.js(choisir)
    vise = """(() => { const g = document.querySelector('.js-plotly-plot');
        const t = g._fullData.find(x => x.name === 'Gains'), i = Math.floor(t.x.length * .6);
        const r = g.querySelector('.nsewdrag').getBoundingClientRect(), l = g._fullLayout;
        return {x: r.left + l.xaxis.d2p(t.x[i]), y: r.top + l.yaxis.d2p(t.y[i]),
                texte: t.customdata[i].split('<br>'), n: t.x.length}; })()"""
    pari = "document.querySelector('.js-plotly-plot')._fullLayout.xaxis.type === 'linear'"
    _attendre(site, f"{pari} === {'true' if axe == 'Par pari' else 'false'}", f"l'axe {axe}")
    time.sleep(1.2)
    p = site.js(vise)
    for dx in (-3, 0):
        site.cdp("Input.dispatchMouseEvent", type="mouseMoved", x=p["x"] + dx, y=p["y"])
        time.sleep(0.25)
    # Le point vraiment survole, a un pixel pres : c'est LUI qui doit s'ouvrir.
    survole = site.js("document.querySelector('.js-plotly-plot')._hoverdata[0].customdata")
    site.clic(p["x"], p["y"])
    _attendre(site, "!!document.querySelector('[role=dialog] .tn-duo')", "la fenêtre du match")
    ouvert = site.js("document.querySelector('[role=dialog]').innerText")
    # L'infobulle ecrit « A - B », la fenetre « A contre B » : les memes noms.
    assert survole.split("<br>")[0].replace(" - ", " contre ") in ouvert, (survole, ouvert[:200])


def test_l_actualisation_ne_referme_PAS_la_fenetre(site):
    """Les paris en cours s'actualisent seuls. La fenetre ouverte par-dessus
    doit survivre au passage -- on l'attend donc vraiment."""
    _ouvrir(site, "paris?vue=en-cours", "Paris")
    bouton = """(() => { const b = [...document.querySelectorAll('button')]
        .find(x => x.innerText.trim() === 'Détail'); if (!b) return null;
        const r = b.getBoundingClientRect(); return {x: r.left + 5, y: r.top + r.height / 2}; })()"""
    _attendre(site, bouton, "un bouton « Détail »")
    # La page se tasse d'une vingtaine de pixels en finissant de se dessiner :
    # on vise un bouton IMMOBILE, sinon le clic tombe a cote.
    b = None
    while b != (vu := site.js(bouton)):
        b = vu
        time.sleep(0.4)
    site.clic(b["x"], b["y"])
    ouverte = "!!document.querySelector('[role=dialog]')"
    _attendre(site, ouverte, "la fenêtre")
    heure = "(document.body.innerText.match(/actualisé à (\\S+)/) || [])[1]"
    avant = site.js(heure)
    assert avant, "la zone doit dire l'heure de sa derniere lecture"
    _attendre(site, f"{heure} !== {avant!r}", "une actualisation", 25)
    time.sleep(0.8)
    assert site.js(ouverte), "l'actualisation a referme la fenetre"


@pytest.mark.parametrize("chemin", ["", "paris", "performance", "live", "systeme?vue=cotes"])
def test_rien_ne_deborde_sur_un_telephone(site, chemin):
    site.cdp("Emulation.setDeviceMetricsOverride", width=390, height=844,
             deviceScaleFactor=2, mobile=True)
    try:
        _ouvrir(site, chemin)
        _attendre(site, "document.querySelectorAll('[class*=tn-], .liste-dense').length > 2",
                  "le contenu")
        time.sleep(0.5)
        assert site.js("document.documentElement.scrollWidth") <= 390
        # L'etiquette « Données fictives » reste en bas, jamais sur le menu.
        assert site.js("document.querySelector('.tn-etat').getBoundingClientRect().top") > 700
        barre = site.js("document.querySelector('.st-key-barre').getBoundingClientRect().height")
        assert barre <= 96, f"la barre doit tenir en deux rangees, pas trois ({barre} px)"
    finally:
        site.cdp("Emulation.setDeviceMetricsOverride", width=1440, height=900,
                 deviceScaleFactor=1, mobile=False)


@pytest.mark.parametrize("largeur", [360, 390])
def test_un_telephone_montre_les_CINQ_entrees_et_se_touche_du_doigt(site, largeur):
    """Une entree hors de l'ecran, sans rien pour l'annoncer, n'existe pas ; un
    bouton de 30 px se rate du pouce."""
    site.cdp("Emulation.setDeviceMetricsOverride", width=largeur, height=800,
             deviceScaleFactor=2, mobile=True)
    try:
        _ouvrir(site, "paris", "Paris")
        _attendre(site, "document.querySelectorAll('[data-testid=stButtonGroup] button').length > 3",
                  "les choix de vue")
        time.sleep(0.6)
        bords = site.js("""[...document.querySelectorAll('.st-key-barre_nav a p')]
            .map(p => p.getBoundingClientRect()).map(r => [r.left, r.right])""")
        assert len(bords) == 5 and all(g >= 0 and d <= largeur for g, d in bords), bords
        assert all(a[1] <= b[0] for a, b in zip(bords, bords[1:])), "deux entrees se touchent"
        petits = site.js("""[...document.querySelectorAll('[data-testid=stButtonGroup] button')]
            .map(b => b.getBoundingClientRect().height).filter(h => h && h < 43)""")
        assert petits == []
    finally:
        site.cdp("Emulation.setDeviceMetricsOverride", width=1440, height=900,
                 deviceScaleFactor=1, mobile=False)


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_l_onglet_choisi_se_LIT(site, theme):
    """Streamlit a change le nom de ces boutons entre deux versions : la regle
    ne s'appliquait plus que sur l'une, en silence. Et une fois, la regle de
    base a battu celle du choix : bleu nuit sur bleu nuit."""
    _ouvrir(site, "performance", "Performance")
    choisi = ("[...document.querySelectorAll('[data-testid=stButtonGroup] button')]"
              ".find(b => b.innerText.trim() === 'Courbe')")
    _attendre(site, f"!!{choisi}", "la vue Courbe")
    site.js(f"document.documentElement.style.colorScheme = '{theme}';"
            f"document.querySelector('.stApp').style.colorScheme = '{theme}'")
    time.sleep(0.3)
    attendu = {"light": "rgb(255, 255, 255)", "dark": "rgb(12, 28, 64)"}[theme]
    assert site.js(f"getComputedStyle({choisi}.querySelector('p')).color") == attendu
    fond = {"light": "rgb(36, 89, 204)", "dark": "rgb(221, 242, 71)"}[theme]
    assert site.js(f"getComputedStyle({choisi}).backgroundColor") == fond
