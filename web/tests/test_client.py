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
PORTES = ["saison", "en-jeu", "a-venir", "direct", "plus"]
PAGES = [*PORTES, "paris", "calendrier", "joueurs", "modele", "risque", "sante"]
TITRES = dict(zip(PAGES, ["Saison", "En jeu", "À venir", "Direct", "Plus", "Tous les paris", "Calendrier", "Joueurs",
                         "Modèle", "Risque", "Santé"]))
GEANT = "document.querySelector('.geant .cache').textContent"
CHEMIN = "document.querySelector('.chemin').innerText.split(/\\n+/).map(t => t.trim()).filter(Boolean)"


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
    porte = page if page in PORTES else "plus"
    attendre(nav, f"document.querySelector('nav a[aria-current]').hash === '#{porte}' && document.title.startsWith({json.dumps(TITRES[page])}) && !!document.querySelector('main h1')", page)
    time.sleep(0.15)


def propre(t):
    return re.sub(r"[\u00a0\u202f\s]+", " ", t).strip()


def ecrit(v, d=0, signe=True):
    n = f"{abs(v):,.{d}f}".replace(",", " ").replace(".", ",")
    return ("−" if v < 0 else "+" if signe and float(n.replace(" ", "").replace(",", ".")) else "") + n + " €"


def geant(nav):
    return propre(nav.js(GEANT))


def attendre_geant(nav, texte):
    attendre(nav, f"{GEANT}.replace(/[\\u00a0\\u202f]/g, ' ') === {json.dumps(texte)}", texte)


def gain(l):
    return sum(o["gain"] for o in l)


def rangees(nav):
    """[nom, nombre de paris, gain] de chaque rangee ou l'on peut descendre."""
    return [[propre(x) for x in r] for r in nav.js(
        "[...document.querySelectorAll('.rang:has(.nom)')].map(r => [r.querySelector('.nom').textContent, r.querySelector('small').textContent, r.querySelector('.g').textContent])")]


def descendre(nav, nom):
    nav.js(f"[...document.querySelectorAll('.rang:has(.nom)')].find(r => r.querySelector('.nom').textContent === {json.dumps(nom)}).click()")
    attendre(nav, f"document.querySelector('[data-bout]')?.textContent === {json.dumps(nom)}", nom)


def par(nav, dimension):
    nav.js("document.querySelector('section h2 [aria-haspopup]').click()")
    nav.js(f"[...document.querySelectorAll('[role=option] button')].find(b => b.textContent === {json.dumps(dimension)}).click()")
    attendre(nav, f"document.querySelector('section h2 [aria-haspopup]').textContent.trim() === {json.dumps(dimension.lower())}", dimension)


def touche(nav, nom, code):
    nav.cdp("Input.dispatchKeyEvent", type="keyDown", key=nom, code=nom, windowsVirtualKeyCode=code)


def fermer(nav):
    touche(nav, "Escape", 27)
    attendre(nav, "!document.querySelector('dialog')", "la fermeture au clavier")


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


# ── Calme ────────────────────────────────────────────────────────────


def test_le_premier_ecran_reste_CALME(site):
    """Le reproche etait « trop fouilli » : rien d'ouvert, et peu de choses a toucher."""
    dedans(site)
    assert not site.js("!!document.querySelector('[aria-expanded=true], dialog')")
    visibles = site.js("""[...document.querySelectorAll('a, button, [role=slider], input, select')].filter(e => {
        const b = e.getBoundingClientRect(); return b.width && b.top < innerHeight && b.bottom > 0; }).length""")
    assert visibles <= 17, visibles
    assert len(site.js("[...document.querySelectorAll('header nav a')].map(a => a.textContent)")) == 5


# ── Descendre, remonter ──────────────────────────────────────────────


def test_le_grand_chiffre_et_ses_details_sont_ceux_du_serveur(site):
    _, p = dedans(site)
    assert geant(site) == ecrit(gain(p))
    site.js("document.querySelector('.plus').click()")
    attendre(site, "document.querySelectorAll('.faits dd').length === 6", "les chiffres")
    vus = [propre(x) for x in site.js("[...document.querySelectorAll('.faits dd')].map(e => e.textContent)")]
    assert vus[0] == ecrit(sum(o["mise"] for o in p), signe=False) and vus[2] == ecrit(sum(o["attendu"] for o in p))
    assert vus[3] == f"{100 * sum(o['gain'] > 0 for o in p) / len(p):.0f} %"


def test_descendre_deux_crans_puis_remonter_avec_RETOUR(site):
    _, p = dedans(site)
    descendre(site, "WTA")
    wta = [o for o in p if o["circuit"] == "WTA"]
    attendre_geant(site, ecrit(gain(wta)))
    descendre(site, "Terre battue")
    terre = [o for o in wta if o["surface"] == "Terre battue"]
    attendre_geant(site, ecrit(gain(terre)))
    assert site.js(CHEMIN) == ["Saison 2026", "WTA", "Terre battue"]
    site.js("history.back()")
    attendre_geant(site, ecrit(gain(wta)))
    site.js("history.back()")
    attendre_geant(site, ecrit(gain(p)))
    assert site.js(CHEMIN) == ["Saison 2026"]


def test_le_chemin_suit_sur_les_pages_d_analyse(site):
    _, p = dedans(site)
    descendre(site, "Doubles")
    l = [o for o in p if o["circuit"] == "Doubles"]
    aller(site, "paris")
    assert propre(site.js("document.querySelector('.bilan').textContent")) == f"{len(l)} paris, {ecrit(gain(l))}"
    aller(site, "joueurs")
    assert site.js("document.querySelector('main .champ').placeholder").startswith(f"Parmi {len({o['joueur'] for o in l})} ")
    site.js("document.querySelector('.chemin .x').click()")
    attendre(site, f"{CHEMIN}.length === 1", "le chemin vide")
    aller(site, "saison")
    assert geant(site) == ecrit(gain(p))


@pytest.mark.parametrize("dimension", ["Compétition", "Surface", "Cote", "Mois", "Tour", "Type de tournoi", "Marge",
                                       "Jour de la semaine"])
def test_chaque_rangee_mene_a_ce_qu_elle_annonce(site, dimension):
    dedans(site)
    total = geant(site)
    par(site, dimension)
    nom, paris, gains = rangees(site)[1]
    descendre(site, nom)
    attendre_geant(site, gains)
    assert propre(site.js("document.querySelector('.plus').textContent")) == paris
    site.js("document.querySelector('.chemin button').click()")
    attendre_geant(site, total)


def test_changer_de_saison_oublie_le_chemin(site):
    s, _ = dedans(site)
    avant = s["saisons"][1]
    p = en_objets(lire(site, f"paris?saison={avant}"))
    site.js("document.querySelector('.chemin [aria-haspopup]').click()")
    site.js(f"[...document.querySelectorAll('[role=option] button')].find(b => b.textContent === 'Saison {avant}').click()")
    attendre_geant(site, ecrit(gain(p)))
    assert site.js(CHEMIN) == [f"Saison {avant}"]
    assert not site.js("!!document.querySelector('.sous [role=radio]')"), "« 7 jours » n'a pas de sens dans une saison finie"


def test_toutes_les_saisons_a_la_fois_sur_CHAQUE_page(site):
    """Deux mois de janvier, deux 3 mars : rien ne doit se confondre ni se figer."""
    dedans(site)
    p = en_objets(lire(site, "paris?saison=Toutes"))
    site.js("document.querySelector('.chemin [aria-haspopup]').click()")
    site.js("[...document.querySelectorAll('[role=option] button')].at(-1).click()")
    attendre_geant(site, ecrit(gain(p)))
    n = f"{len(p):,}".replace(",", " ") + " paris"
    attendre(site, f"document.querySelector('.plus').textContent.replace(/[\\u00a0\\u202f]/g, ' ') === {json.dumps(n)}", n)
    assert [r[2] for r in rangees(site)] == [ecrit(gain([o for o in p if o["circuit"] == k])) for k in ("ATP", "WTA", "Doubles")]
    for page in PAGES[1:]:
        aller(site, page)
        _tout_ouvrir(site)
        vu = site.js("document.querySelector('main').innerText")
        assert not re.search("NaN|undefined|Infinity", vu), page
        assert site.js("__erreurs") == [], page
    aller(site, "calendrier")
    assert site.js("document.querySelectorAll('.mois button').length") == len({o["quand"][:10] for o in p})


def test_les_derniers_jours(site):
    s, p = dedans(site)
    from datetime import date, timedelta
    depuis = (date.fromisoformat(s["maintenant"][:10]) - timedelta(days=29)).isoformat()
    site.js("[...document.querySelectorAll('[role=radio]')].find(b => b.textContent === '30 j').click()")
    attendre_geant(site, ecrit(gain([o for o in p if o["quand"][:10] >= depuis])))
    assert len(site.js(CHEMIN)) == 1, "les 30 jours se lisent sur le bouton, pas deux fois"


# ── La courbe ────────────────────────────────────────────────────────


def _boite(nav):
    return nav.js("(() => { const b = document.querySelector('.courbe svg').getBoundingClientRect(); return [b.x, b.y, b.width]; })()")


def _souris(nav, type_, x, y, buttons=0):
    nav.cdp("Input.dispatchMouseEvent", type=type_, x=x, y=y, button="left" if type_ != "mouseMoved" or buttons else "none",
            buttons=buttons, clickCount=0 if type_ == "mouseMoved" else 1)


def test_survoler_lit_un_pari_et_le_toucher_l_ouvre(site):
    _, p = dedans(site)
    x, y, w = _boite(site)
    _souris(site, "mouseMoved", x + w * .5, y + 100)
    attendre(site, "!!document.querySelector('.cadre p')", "le pari survole")
    joueur, c, vus = site.js("document.querySelector('.cadre p b').textContent"), 0, {}
    for o in p:
        c += o["gain"]
        vus.setdefault(o["joueur"], []).append(ecrit(c))
    assert geant(site) in vus[joueur], "le grand chiffre est le cumul a CE pari"
    _souris(site, "mousePressed", x + w * .5, y + 100, 1)
    _souris(site, "mouseReleased", x + w * .5, y + 100)
    attendre(site, f"document.querySelector('dialog h2')?.textContent === {json.dumps(joueur)}", joueur)
    fermer(site)


def test_glisser_sur_la_courbe_choisit_une_periode(site):
    _, p = dedans(site)
    x, y, w = _boite(site)
    _souris(site, "mouseMoved", x + w * .4, y + 100)
    _souris(site, "mousePressed", x + w * .4, y + 100, 1)
    for k in range(1, 6):
        _souris(site, "mouseMoved", x + w * (.4 + .05 * k), y + 100, 1)
    _souris(site, "mouseReleased", x + w * .65, y + 100)
    attendre(site, f"{CHEMIN}.length === 2", "la periode")
    assert " au " in site.js(CHEMIN)[1]
    n = int(re.sub(r"\D", "", site.js("document.querySelector('.plus').textContent")))
    assert 0.15 * len(p) < n < 0.35 * len(p)


def test_la_courbe_se_parcourt_au_clavier(site):
    _, p = dedans(site)
    site.js("document.querySelector('.courbe svg').focus()")
    for _ in range(3):
        touche(site, "ArrowLeft", 37)
    attendre(site, f"document.querySelector('.cadre p b')?.textContent === {json.dumps(p[-3]['joueur'])}", p[-3]["joueur"])
    touche(site, "Enter", 13)
    attendre(site, f"document.querySelector('dialog h2')?.textContent === {json.dumps(p[-3]['joueur'])}", "sa fiche")
    fermer(site)


def test_l_attendu_ne_vient_que_si_on_le_demande(site):
    dedans(site)
    assert not site.js("!!document.querySelector('.courbe .tirets')")
    site.js("document.querySelector('.dit').click()")
    attendre(site, "!!document.querySelector('.courbe .tirets') && !!document.querySelector('.courbe .zone')", "l'attendu et sa zone")


# ── Les autres pages ─────────────────────────────────────────────────


def test_les_paris_en_jeu_s_ouvrent_sur_place(site):
    s, _ = dedans(site, "en-jeu")
    e = s["en_cours"]
    assert geant(site) == ecrit(sum(o["mise"] for o in e), 2, False)
    noms = site.js("[...document.querySelectorAll('.rang .q')].map(q => q.firstChild.textContent)")
    assert sorted(noms) == sorted(o["joueur"] for o in e)
    site.js("document.querySelectorAll('.rang')[1].click()")
    attendre(site, "document.querySelectorAll('.detail').length === 1", "un pari ouvert")
    site.js("document.querySelectorAll('.rang')[2].click()")
    attendre(site, "document.querySelectorAll('.detail').length === 1 && document.querySelectorAll('.rang')[2].ariaExpanded === 'true'", "un seul a la fois")


def test_deux_lignes_identiques_ne_figent_RIEN(site):
    """Un pari place en deux fois : la base fictive n'en a pas, la vraie si."""
    s, _ = dedans(site, "en-jeu")
    site.js("""const vraie = window.fetch; window.fetch = async (u, o) => { const r = await vraie(u, o); if (!String(u).includes('/api/suivi')) return r;
        const d = await r.json(); d.en_cours.push({...d.en_cours[0]}); d.a_venir.push({...d.a_venir[0]});
        return new Response(JSON.stringify(d), {status: 200, headers: {'content-type': 'application/json'}}); }""")
    attendre(site, f"document.querySelectorAll('.rang').length === {len(s['en_cours']) + 1}", "le pari en double")
    aller(site, "a-venir")
    site.js("[...document.querySelectorAll('main [role=radio]')].at(-1).click()")
    attendre(site, f"document.querySelectorAll('.rang').length === {len(s['a_venir']) + 1}", "le match en double")
    assert site.js("__erreurs") == []


def test_les_opportunites_sont_celles_du_ROBOT(site):
    s, _ = dedans(site, "a-venir")
    bons = [m for m in s["a_venir"] if m["a"]["ok"] or m["b"]["ok"]]
    libres = [m for m in bons if not m["parie"]]
    assert geant(site) == str(len(libres)) and site.js("document.querySelectorAll('.rang').length") == len(libres)
    for k, n in ((1, len(bons) - len(libres)), (2, len(s["a_venir"]))):
        site.js(f"document.querySelectorAll('main [role=radio]')[{k}].click()")
        attendre(site, f"document.querySelectorAll('.rang').length === {n}", f"{n} matchs")


def test_le_direct_montre_chaque_match_et_l_ouvre(site):
    dedans(site, "direct")
    attendre(site, "!!document.querySelector('.match')", "les matchs")
    d = lire(site, "direct")
    assert site.js("document.querySelectorAll('.match').length") == len(d["en_cours"]) + len(d["finis"])
    site.js("document.querySelector('.match').click()")
    attendre(site, "!!document.querySelector('dialog[open] svg path.s')", "la courbe des cotes")
    site.js("document.querySelector('dialog .x').click()")
    attendre(site, "!document.querySelector('dialog')", "la fermeture")


def test_la_recherche_et_la_fiche(site):
    _, p = dedans(site, "paris")
    nom = p[-1]["joueur"]
    site.js(f"(() => {{ const c = document.querySelector('main .champ'); c.value = {json.dumps(nom.upper())}; c.dispatchEvent(new Event('input', {{bubbles: true}})); }})()")
    n = sum(nom in o["match"] for o in p)
    attendre(site, f"parseInt(document.querySelector('.bilan').textContent) === {n}", f"{n} paris")
    site.js("document.querySelector('.rang').click()")
    attendre(site, "!!document.querySelector('dialog[open] .gros')", "la fiche")
    assert propre(site.js("document.querySelector('dialog .gros').textContent")) == ecrit(p[-1]["gain"], 2)
    assert not site.js("!!document.querySelector('dialog .m')"), "les mesures restent repliees"
    attendre(site, "document.querySelector('dialog section:last-of-type small').textContent.includes('mesure')", "les mesures lues")
    site.js("document.querySelector('dialog section:last-of-type button').click()")
    attendre(site, "document.querySelectorAll('dialog .m').length > 3", "les mesures du modele")
    fermer(site)


def test_les_jours_du_tableau_ont_LEUR_total_meme_coupes(site):
    """La liste s'arrete au 50e pari, parfois au milieu d'un jour : le total du jour reste entier."""
    _, p = dedans(site, "paris")
    jours = {}
    for o in p:
        jours[o["quand"][:10]] = jours.get(o["quand"][:10], 0) + o["gain"]
    vus = [propre(t) for t in site.js("[...document.querySelectorAll('main section h2')].map(h => h.children[1].textContent)")]
    assert len(vus) > 5 and vus == [ecrit(jours[j]) for j in sorted(jours, reverse=True)[:len(vus)]]


def test_un_jour_du_calendrier_s_ouvre(site):
    _, p = dedans(site, "calendrier")
    jour = p[len(p) // 2]["quand"][:10]
    l = [o for o in p if o["quand"].startswith(jour)]
    rang = sorted({o["quand"][:10] for o in p}).index(jour)
    site.js(f"document.querySelectorAll('.mois button')[{rang}].click()")
    attendre(site, "!!document.querySelector('dialog .somme')", "la journee")
    assert propre(site.js("document.querySelector('dialog .somme').textContent")) == ecrit(gain(l))
    assert site.js("document.querySelectorAll('dialog .rang').length") == len(l)
    fermer(site)


def _tout_ouvrir(nav):
    """Chaque pli, chaque rangee : ce qui est cache doit tenir aussi."""
    nav.js("[...document.querySelectorAll('main [aria-expanded=false]:not([aria-haspopup])')].slice(0, 12).forEach(b => b.click())")
    time.sleep(0.6)


def test_toutes_les_pages_tiennent_quand_il_n_y_a_RIEN(site):
    _, p = dedans(site)
    # Un pari seul, puis plus aucun : on y va par la periode, un jour sans pari.
    joues = {o["quand"][:10] for o in p}
    from datetime import date, timedelta
    j = date.fromisoformat(p[0]["quand"][:10])
    while j.isoformat() in joues:
        j += timedelta(days=1)
    n = (j - date(1970, 1, 1)).days
    site.js(f"history.pushState({{per: [{n}, {n}], chemin: []}}, ''); dispatchEvent(new PopStateEvent('popstate', {{state: {{per: [{n}, {n}], chemin: []}}}}))")
    attendre_geant(site, "0 €")
    for page in ("paris", "calendrier", "joueurs", "modele", "risque", "saison"):
        aller(site, page)
        _tout_ouvrir(site)
        vu = site.js("document.querySelector('main').innerText")
        assert len(vu) > 20 and not re.search("NaN|undefined|Infinity", vu), page
    assert site.js("__erreurs") == []


# ── Montrer le site a quelqu'un ──────────────────────────────────────


def test_les_euros_masques_le_sont_PARTOUT_et_le_choix_dure(site):
    dedans(site, "plus")
    site.js("document.querySelector('main [role=switch]').click()")
    attendre(site, "localStorage.getItem('unites') === '1'", "les unites")
    for page in PAGES:
        aller(site, page)
        if page == "direct":
            attendre(site, "!!document.querySelector('.match')", "les matchs")
        _tout_ouvrir(site)
        vu = site.js("document.body.innerText + [...document.querySelectorAll('[title],[aria-label]')].map(e => e.title + e.ariaLabel).join(' ')")
        assert "€" not in vu, (page, [l for l in vu.split("\n") if "€" in l][:3])
    site.cdp("Page.reload")
    time.sleep(0.4)
    aller(site, "saison")
    attendre(site, f"{GEANT}.endsWith('u')", "les unites, encore")
    site.js("localStorage.clear()")


# ── Partout ──────────────────────────────────────────────────────────


@pytest.mark.parametrize("largeur", [360, 390, 768, 1024, 1440, 1920])
def test_rien_ne_deborde_et_tout_se_touche(site, largeur):
    try:
        ecran(site, largeur, 860)
        dedans(site)
        for page in PAGES:
            aller(site, page)
            _tout_ouvrir(site)
            assert site.js("document.documentElement.scrollWidth") <= largeur, page
            if largeur < 600:
                petits = site.js("""[...document.querySelectorAll('main button, main a, main input:not([type=range]), nav a')].filter(b => !b.closest('.mois, .x, .phrase'))
                    .map(b => [b.innerText.slice(0, 20), b.getBoundingClientRect().height]).filter(x => x[1] && x[1] < 40)""")
                assert petits == [], page
        assert site.js("__erreurs") == []
    finally:
        ecran(site, 1440, 900)


def test_l_actualisation_garde_le_chemin_et_ce_qui_est_ouvert(site):
    dedans(site)
    descendre(site, "Doubles")
    site.js("document.querySelector('.plus').click()")
    vu = geant(site)
    lus = "performance.getEntriesByType('resource').filter(e => e.name.includes('/api/suivi')).length"
    avant = site.js(lus)
    attendre(site, f"{lus} > {avant + 1}", "deux actualisations")
    assert geant(site) == vu and site.js(CHEMIN) == ["Saison 2026", "Doubles"] and site.js("!!document.querySelector('.faits')")


# ── Se lire ──────────────────────────────────────────────────────────


def _luminance(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, v, b = (x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c)
    return .2126 * r + .7152 * v + .0722 * b


def test_chaque_couleur_de_texte_se_lit_sur_chaque_fond():
    css = (CLIENT / "src" / "style.css").read_text(encoding="utf-8")
    j = dict(re.findall(r"--([\w-]+): (#[0-9a-f]{6})", css))
    # Les fonds reels : la page, une rangee ouverte, un bouton, une feuille.
    for fond in (j["fond"], j["leve"], j["leve2"], "#15171b"):
        for texte in ("encre", "e2", "e3", "vert", "rouge", "ambre", "bleu", "atp", "wta", "dbl"):
            a, b = sorted((_luminance(j[texte]), _luminance(fond)), reverse=True)
            assert (a + .05) / (b + .05) >= 4.5, (texte, fond, round((a + .05) / (b + .05), 2))
