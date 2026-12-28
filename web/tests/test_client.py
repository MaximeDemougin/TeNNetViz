"""Le nouveau site, servi par son vrai serveur et lu par un vrai navigateur.

Il faut l'avoir construit (`npm run build` dans `web/client`), Chrome, et
`websocket-client`. Sans l'un des trois, ces tests se sautent.
"""

import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "tests"))
pytest.importorskip("websocket", reason="websocket-client absent")
from test_navigateur import CHROME, _Navigateur, _port_libre  # noqa: E402

CLIENT = RACINE / "web" / "client"
pytestmark = pytest.mark.skipif(CHROME is None or not (CLIENT / "dist" / "index.html").exists(),
                                reason="navigateur absent, ou client pas construit")
PAGES = ["dashboard", "paris-en-cours", "matchs-a-venir", "en-direct", "historique", "calendrier",
         "joueurs", "modele", "risque", "sante"]
CARTES = "[...document.querySelectorAll('.quatre .k .g')].map(e => e.textContent)"


@pytest.fixture(scope="module")
def site():
    port, nav = _port_libre(), None
    serveur = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "web.serveur.app:app", "--port", str(port)], cwd=RACINE,
        env={**os.environ, "TENNETVIZ_DEMO": "1"}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(80):
            try:
                urllib.request.urlopen(f"http://localhost:{port}/api/session", timeout=1)
                break
            except Exception:
                time.sleep(0.25)
        nav = _Navigateur(_port_libre())
        nav.adresse = f"http://localhost:{port}"
        # L'actualisation d'une minute, ramenee a une seconde et demie.
        nav.cdp("Page.addScriptToEvaluateOnNewDocument", source=(
            "const s = setInterval; window.setInterval = (f, d, ...a) => s(f, d === 60000 ? 1500 : d, ...a);"))
        # Sans fenetre au premier plan, Chrome finit par ne plus livrer la souris ni
        # le clavier d'un test a l'autre.
        nav.cdp("Emulation.setFocusEmulationEnabled", enabled=True)
        # Une erreur du navigateur ne se voit pas a l'ecran : on les garde toutes.
        nav.cdp("Page.addScriptToEvaluateOnNewDocument", source=(
            "window.__erreurs = []; addEventListener('error', e => __erreurs.push(e.message));"
            "addEventListener('unhandledrejection', e => __erreurs.push(String(e.reason)));"))
        ecran(nav, 1440, 900)
        yield nav
    finally:
        if nav is not None:
            nav.fermer()
        serveur.terminate()
        serveur.wait(timeout=15)


def ecran(nav, largeur, hauteur):
    nav.cdp("Emulation.setDeviceMetricsOverride", width=largeur, height=hauteur, deviceScaleFactor=1,
            mobile=largeur < 600)


def attendre(nav, condition, quoi, delai=12.0):
    fin = time.time() + delai
    while time.time() < fin:
        if nav.js(condition):
            return
        time.sleep(0.1)
    pytest.fail(f"jamais vu : {quoi}")


def remplir(nav, champ, valeur):
    nav.js(f"(() => {{ const c = document.querySelector('{champ}'); c.value = {json.dumps(valeur)}; "
           "c.dispatchEvent(new Event('input', {bubbles: true})); })()")


def dehors(nav):
    nav.cdp("Page.navigate", url=nav.adresse + "/?" + str(time.time()))
    attendre(nav, "!!document.querySelector('form, main h1')", "le site")
    nav.js("fetch('/api/deconnexion', {method: 'POST'}).then(() => localStorage.clear())")
    nav.cdp("Page.navigate", url=nav.adresse + "/?" + str(time.time()))
    attendre(nav, "!!document.querySelector('form')", "la connexion")


def dedans(nav, page="dashboard"):
    """Une page neuve, sans filtre, en euros. Rend ce que dit le serveur."""
    nav.cdp("Page.navigate", url=nav.adresse + f"/?{time.time()}#{page}")
    attendre(nav, "!!document.querySelector('form, main h1')", "le site")
    if nav.js("!!document.querySelector('form')"):
        remplir(nav, "#identifiant", "demo")
        remplir(nav, "#passe", "demo")
        nav.js("document.querySelector('form').requestSubmit()")
        attendre(nav, "!!document.querySelector('main h1')", "le tableau de bord")
    if nav.js("localStorage.getItem('unites') === '1'"):
        nav.js("localStorage.clear()")
        return dedans(nav, page)
    return lire(nav, "suivi"), en_objets(lire(nav, "paris"))


def lire(nav, quoi):
    return nav.js(f"fetch('/api/{quoi}').then(r => r.json())")


def en_objets(p):
    return [dict(zip(p["colonnes"], ligne)) for ligne in p["lignes"]]


def aller(nav, page):
    nav.js(f"location.hash = '{page}'")
    attendre(nav, f"document.querySelector('aside a[aria-current]').hash === '#{page}' && !!document.querySelector('main h1')", page)


def propre(t):
    return re.sub(r"[\u00a0\u202f\s]+", " ", t).strip()


def ecrit(v, d=0, signe=True):
    n = f"{abs(v):,.{d}f}".replace(",", " ").replace(".", ",")
    return ("−" if v < 0 else "+" if signe and float(n.replace(" ", "").replace(",", ".")) else "") + n + " €"


def cartes(nav):
    return [propre(t) for t in nav.js(CARTES)]


def gain(l):
    return sum(o["gain"] for o in l)


def puce(nav, texte):
    nav.js(f"[...document.querySelectorAll('aside .puces button')].find(b => b.textContent === '{texte}').click()")


# ── Entrer ───────────────────────────────────────────────────────────


def test_un_refus_se_dit_au_bon_endroit(site):
    dehors(site)
    remplir(site, "#identifiant", "demo")
    remplir(site, "#passe", "non")
    site.js("document.querySelector('form').requestSubmit()")
    attendre(site, "document.querySelector('#erreur').textContent.includes('incorrect')", "le refus")
    assert site.js("document.activeElement.id") == "passe"
    remplir(site, "#passe", "demo")
    assert site.js("document.querySelector('#erreur').textContent.trim()") == ""


# ── Les chiffres ─────────────────────────────────────────────────────


def test_les_cartes_disent_les_chiffres_du_serveur(site):
    _, p = dedans(site)
    assert cartes(site) == [f"{len(p):,}".replace(",", " "), ecrit(sum(o["mise"] for o in p), signe=False),
                            ecrit(gain(p)), ecrit(sum(o["attendu"] for o in p))]


def test_un_filtre_vaut_pour_TOUTES_les_pages_d_analyse(site):
    _, p = dedans(site)
    puce(site, "WTA")
    puce(site, "Terre")
    l = [o for o in p if o["circuit"] == "WTA" and o["surface"] == "Terre battue"]
    attendre(site, f"{CARTES}[0] === '{len(l)}'", f"{len(l)} paris")
    assert cartes(site)[2] == ecrit(gain(l))
    aller(site, "historique")
    assert propre(site.js("document.querySelector('.barre p').textContent")).startswith(f"{len(l)} paris")
    aller(site, "joueurs")
    assert propre(site.js("document.querySelector('.barre p').textContent")).startswith(
        f"{len({o['joueur'] for o in l})} joueurs")
    aller(site, "dashboard")
    assert cartes(site)[0] == str(len(l)), "le filtre a survecu au changement de page"
    site.js("[...document.querySelectorAll('aside .bt')].at(-1).click()")
    attendre(site, f"{CARTES}[0].replace(/\\D/g, '') === '{len(p)}'", "tout remis")


@pytest.mark.parametrize("dimension", ["Compétition", "Surface", "Cote", "Tour", "Mois", "Semaine"])
def test_une_ligne_du_tableau_filtre_la_page_et_se_defait(site, dimension):
    dedans(site)
    site.js(f"[...document.querySelectorAll('[role=radio]')].find(b => b.textContent === '{dimension}').click()")
    attendre(site, f"document.querySelector('thead th').textContent.trim().startsWith('{dimension}')", dimension)
    avant = cartes(site)
    paris, gains = site.js("(() => { const c = document.querySelectorAll('tbody tr')[1].cells; return [c[1].textContent, c[6].textContent]; })()")
    site.js("document.querySelectorAll('tbody tr')[1].click()")
    attendre(site, f"{CARTES}[0] === {json.dumps(paris)}", f"{paris} paris")
    assert cartes(site)[2] == propre(gains)
    site.js("[...document.querySelectorAll('aside .bt')].at(-1).click()")
    attendre(site, f"{CARTES}[0] !== {json.dumps(paris)}", "tout remis")
    assert cartes(site) == avant


def test_changer_de_saison_change_tout_et_oublie_les_filtres(site):
    s, _ = dedans(site)
    puce(site, "ATP")
    avant = s["saisons"][1]
    p = en_objets(lire(site, f"paris?saison={avant}"))
    site.js(f"(() => {{ const s = document.querySelector('aside select'); s.value = '{avant}'; s.dispatchEvent(new Event('change', {{bubbles: true}})); }})()")
    attendre(site, f"document.querySelector('h1').textContent.includes('{avant}')", f"la saison {avant}")
    assert cartes(site)[0] == str(len(p)) and cartes(site)[2] == ecrit(gain(p))
    assert not site.js("!!document.querySelector('.fil')"), "« aujourd'hui » n'a pas de sens dans une saison finie"


# ── La courbe ────────────────────────────────────────────────────────


def _boite(nav):
    return nav.js("(() => { const b = document.querySelector('canvas').getBoundingClientRect(); return [b.x, b.y, b.width]; })()")


def _souris(nav, type_, x, y):
    nav.cdp("Input.dispatchMouseEvent", type=type_, x=x, y=y, button="left", buttons=0 if type_ == "mouseReleased" else 1, clickCount=1)


def test_survoler_lit_un_pari_et_glisser_choisit_une_periode(site):
    _, p = dedans(site)
    x, y, w = _boite(site)
    site.cdp("Input.dispatchMouseEvent", type="mouseMoved", x=x + w * .5, y=y + 150)
    attendre(site, "document.querySelector('.sept .discret').textContent === 'sous le curseur'", "le pari survole")
    match, cumul = site.js("[document.querySelector('article h3').textContent, document.querySelector('.pied b').textContent]")
    c, vus = 0, {}
    for o in p:
        c += o["gain"]
        vus.setdefault(o["match"], []).append(ecrit(c))
    assert propre(cumul) in vus[match], "le cumul est celui de CE pari"
    _souris(site, "mousePressed", x + w * .4, y + 150)
    for k in range(1, 6):
        site.cdp("Input.dispatchMouseEvent", type="mouseMoved", x=x + w * (.4 + .05 * k), y=y + 150, button="left", buttons=1)
    _souris(site, "mouseReleased", x + w * .65, y + 150)
    attendre(site, "!!document.querySelector('.entete .bt')", "la periode")
    n = int(cartes(site)[0])
    assert 0.15 * len(p) < n < 0.35 * len(p)
    jours = propre(site.js("document.querySelector('aside h3 span').textContent"))
    assert " au " in jours


def test_les_fleches_passent_d_un_pari_a_l_autre(site):
    _, p = dedans(site)
    site.js("document.querySelector('canvas').focus()")
    for _ in range(3):
        site.cdp("Input.dispatchKeyEvent", type="keyDown", key="ArrowLeft", code="ArrowLeft", windowsVirtualKeyCode=37)
    attendre(site, f"document.querySelector('article h3').textContent === {json.dumps(p[-3]['match'])}", p[-3]["match"])


# ── Les autres pages ─────────────────────────────────────────────────


def test_les_paris_en_cours_a_l_heure_et_au_centime(site):
    s, _ = dedans(site, "paris-en-cours")
    e = s["en_cours"]
    assert cartes(site) == [str(len(e)), ecrit(sum(o["mise"] for o in e), 2, False),
                            ecrit(sum(o["possible"] for o in e), 2), ecrit(sum(o["attendu"] for o in e), 2)]
    noms = site.js("[...document.querySelectorAll('.cartes .qui b')].map(b => b.textContent)")
    assert noms == [o["joueur"] for o in e if o["commence"]] + [o["joueur"] for o in e if not o["commence"]]


def test_les_opportunites_sont_celles_du_ROBOT(site):
    s, _ = dedans(site, "matchs-a-venir")
    bons = [m for m in s["a_venir"] if m["a"]["ok"] or m["b"]["ok"]]
    assert site.js("document.querySelectorAll('.cartes button').length") == len(bons)
    assert site.js("document.querySelectorAll('.cartes em').length") == sum(m["parie"] for m in bons)
    site.js("document.querySelector('main [role=switch]').click()")
    attendre(site, "document.querySelectorAll('.cartes button').length > " + str(len(bons)), "tous les matchs")


def test_le_direct_montre_chaque_match_et_l_ouvre(site):
    dedans(site, "en-direct")
    attendre(site, "!!document.querySelector('.tournoi button')", "les matchs")
    d = lire(site, "direct")
    assert site.js("document.querySelectorAll('.tournoi button').length") == len(d["en_cours"]) + len(d["finis"])
    site.js("document.querySelector('.mien, .tournoi button').click()")
    attendre(site, "!!document.querySelector('dialog[open] svg path.s')", "la courbe des cotes")
    site.js("document.querySelector('dialog .x').click()")
    attendre(site, "!document.querySelector('dialog')", "la fermeture")


def test_l_historique_cherche_sans_accent_et_ouvre_la_fiche(site):
    _, p = dedans(site, "historique")
    nom = p[-1]["joueur"]
    site.js(f"(() => {{ const c = document.querySelector('main .champ'); c.value = {json.dumps(nom.upper())}; c.dispatchEvent(new Event('input', {{bubbles: true}})); }})()")
    n = sum(nom in o["match"] for o in p)
    attendre(site, f"parseInt(document.querySelector('.barre p').textContent) === {n}", f"{n} paris")
    site.js("document.querySelector('tbody tr').click()")
    attendre(site, "document.querySelectorAll('dialog[open] .m').length > 3", "les mesures du modele")
    assert propre(site.js("document.querySelector('dialog dd').textContent")) == ecrit(p[-1]["mise"], 2, False)
    site.cdp("Input.dispatchKeyEvent", type="keyDown", key="Escape", code="Escape", windowsVirtualKeyCode=27)
    attendre(site, "!document.querySelector('dialog')", "la fermeture au clavier")


def test_un_jour_du_calendrier_devient_LE_filtre(site):
    _, p = dedans(site, "calendrier")
    jour = p[len(p) // 2]["quand"][:10]
    l = [o for o in p if o["quand"].startswith(jour)]
    rang = sorted({o["quand"][:10] for o in p}).index(jour)
    site.js(f"document.querySelectorAll('.cal button')[{rang}].click()")
    aller(site, "dashboard")
    assert cartes(site)[0] == str(len(l)) and cartes(site)[2] == ecrit(gain(l))


def test_toutes_les_pages_tiennent_quand_un_filtre_ne_laisse_RIEN(site):
    dedans(site)
    for t in ("ATP", "Gazon"):
        puce(site, t)
    site.js("[...document.querySelectorAll('aside .puces button')].find(b => b.textContent === '7 j').click()")
    attendre(site, f"{CARTES}[0] === '0'", "plus aucun pari")
    for page in ("historique", "calendrier", "joueurs", "modele", "risque", "dashboard"):
        aller(site, page)
        assert site.js("document.querySelector('main').innerText.length") > 20, page
        assert not re.search("NaN|undefined|Infinity", site.js("document.querySelector('main').innerText")), page
    assert site.js("__erreurs") == []


# ── Montrer le site a quelqu'un ──────────────────────────────────────


def test_les_euros_masques_le_sont_PARTOUT_et_le_choix_dure(site):
    dedans(site)
    site.js("[...document.querySelectorAll('aside [role=switch]')].at(-1).click()")
    attendre(site, f"{CARTES}[2].endsWith('u')", "les unites")
    for page in PAGES:
        aller(site, page)
        time.sleep(0.5)
        if page == "en-direct":
            attendre(site, "!!document.querySelector('.tournoi')", "les matchs")
        vu = site.js("document.body.innerText + [...document.querySelectorAll('[title],[aria-label]')].map(e => e.title + e.ariaLabel).join(' ')")
        assert "€" not in vu, (page, [l for l in vu.split("\n") if "€" in l][:3])
    site.cdp("Page.reload")
    time.sleep(0.4)
    aller(site, "dashboard")
    attendre(site, f"{CARTES}[2]?.endsWith('u')", "les unites, encore")
    site.js("localStorage.clear()")


# ── Partout ──────────────────────────────────────────────────────────


@pytest.mark.parametrize("largeur", [360, 390, 768, 1024, 1440, 1920])
def test_rien_ne_deborde_et_tout_se_touche(site, largeur):
    try:
        ecran(site, largeur, 860)
        dedans(site)
        for page in PAGES:
            aller(site, page)
            time.sleep(0.35)
            assert site.js("document.documentElement.scrollWidth") <= largeur, page
            if largeur < 600:
                petits = site.js("""[...document.querySelectorAll('main button, main select, main input:not([type=range])')].filter(b => !b.closest('.cal, .temps, .barre'))
                    .map(b => [b.innerText.slice(0, 20), b.getBoundingClientRect().height]).filter(x => x[1] && x[1] < 38)""")
                assert petits == [], page
        assert site.js("__erreurs") == []
    finally:
        ecran(site, 1440, 900)


def test_l_actualisation_garde_le_filtre_et_la_page(site):
    dedans(site)
    puce(site, "Doubles")
    vu = cartes(site)
    lus = "performance.getEntriesByType('resource').filter(e => e.name.includes('/api/suivi')).length"
    avant = site.js(lus)
    attendre(site, f"{lus} > {avant + 1}", "deux actualisations")
    assert cartes(site) == vu


# ── Se lire ──────────────────────────────────────────────────────────


def _luminance(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, v, b = (x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c)
    return .2126 * r + .7152 * v + .0722 * b


def test_chaque_couleur_de_texte_se_lit_sur_chaque_fond():
    css = (CLIENT / "src" / "style.css").read_text(encoding="utf-8")
    j = dict(re.findall(r"--([\w-]+): (#[0-9a-f]{6})", css))
    # Les fonds reels : la page, le menu, le haut et le bas d'une carte.
    for fond in (j["fond"], j["menu"], "#1e2128", "#1c1e25"):
        for texte in ("encre", "e2", "e3", "vert", "rouge", "ambre", "bleu", "violet", "atp", "wta", "dbl"):
            a, b = sorted((_luminance(j[texte]), _luminance(fond)), reverse=True)
            assert (a + .05) / (b + .05) >= 4.5, (texte, fond, round((a + .05) / (b + .05), 2))
