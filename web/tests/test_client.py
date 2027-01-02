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
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "tests"))
pytest.importorskip("websocket", reason="websocket-client absent")
from test_navigateur import CHROME, _Navigateur, _port_libre  # noqa: E402

CLIENT = RACINE / "web" / "client"
pytestmark = pytest.mark.skipif(CHROME is None or not (CLIENT / "dist" / "index.html").exists(),
                                reason="navigateur absent, ou client pas construit")
PAGES = ["dashboard", "en-jeu", "a-venir", "paris", "calendrier", "joueurs", "modele", "bankroll", "risque", "sante", "supervision"]
TITRES = dict(zip(PAGES, ["Dashboard", "Paris en cours", "Matchs à venir", "Historique", "Calendrier", "Joueurs",
                         "Calibration", "Bankroll", "Risque", "Alertes", "Supervision"]))
CARTES = "[...document.querySelectorAll('.k4 .n .cache')].map(e => e.textContent.replace(/[\\u00a0\\u202f]/g, ' '))"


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
    nav.cdp("Emulation.setTouchEmulationEnabled", enabled=largeur < 600, maxTouchPoints=5)  # un doigt, pas une souris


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
    attendre(nav, f"document.title === {json.dumps(TITRES[page] + ', TeNNet')} && !!document.querySelector('main h1')", page)
    time.sleep(0.15)


def propre(t):
    return re.sub(r"[\u00a0\u202f\s]+", " ", t).strip()


def ecrit(v, d=0, signe=True):
    # Une moitie pile s'arrondit vers le haut, comme dans le navigateur ; Python irait au pair.
    n = f"{Decimal(abs(v)).quantize(Decimal(1).scaleb(-d), ROUND_HALF_UP):,.{d}f}".replace(",", " ").replace(".", ",")
    return ("−" if v < 0 else "+" if signe and float(n.replace(" ", "").replace(",", ".")) else "") + n + " €"


def gain(l):
    return sum(o["gain"] for o in l)


def cartes(nav, l):
    """Attendre que les quatre cartes disent ces paris-la, au centime du serveur."""
    veut = [ecrit(gain(l)), ecrit(sum(o["attendu"] for o in l)), ecrit(sum(o["mise"] for o in l), signe=False),
            f"{len(l):,}".replace(",", " ")]
    attendre(nav, f"{CARTES}.join('|') === {json.dumps('|'.join(veut))}", " | ".join(veut) + f" (vu : {nav.js(CARTES)})")


def pastille(nav, texte):
    nav.js(f"[...document.querySelectorAll('.filtres button')].find(b => b.textContent.trim() === {json.dumps(texte)}).click()")


def onglet(nav, texte):
    """Un onglet, ou l'un des decoupages ranges derriere « Autres »."""
    if not nav.js(f"(() => {{ const b = [...document.querySelectorAll('main [role=tab]')].find(b => b.firstChild.textContent === {json.dumps(texte)}); b?.click(); return !!b; }})()"):
        choisir_dans(nav, "Autres découpages", texte)
        return time.sleep(0.15)
    attendre(nav, f"document.querySelector('main [role=tab][aria-selected=true]').firstChild.textContent === {json.dumps(texte)}", texte)


def lignes(nav):
    """[nom, paris, gains] de chaque ligne du tableau."""
    return [[propre(x) for x in r] for r in nav.js(
        "[...document.querySelectorAll('tbody tr.clic')].map(r => [r.querySelector('.nom b').textContent, r.querySelector('.nom small').textContent, r.cells[r.cells.length - 2].textContent])")]


def filtrer(nav, *noms):
    nav.js("document.querySelector('.filtres [aria-haspopup=dialog]').click()")
    for n in noms:
        nav.js(f"[...document.querySelectorAll('.volet button')].find(b => b.textContent === {json.dumps(n)}).click()")
    nav.js("document.querySelector('.filtres [aria-haspopup=dialog]').click()")
    attendre(nav, "!document.querySelector('.volet')", "le volet referme")


def choisir_dans(nav, nom, option):
    nav.js(f"document.querySelector('[aria-label={json.dumps(nom)}][aria-haspopup]').click()")
    nav.js(f"[...document.querySelectorAll('[role=option] button')].find(b => b.textContent === {json.dumps(option)}).click()")


JOUR = "document.querySelector('.liste .jour span').textContent"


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


# ── Le dashboard : les filtres ───────────────────────────────────────


def test_les_quatre_cartes_disent_les_chiffres_du_serveur(site):
    _, p = dedans(site)
    cartes(site, p)
    assert site.js("[...document.querySelectorAll('.k4 h3')].map(e => e.textContent)") == \
        ["Gains nets", "Gains attendus", "Mises totales", "Paris"]


def test_les_filtres_s_additionnent_et_RETOUR_les_defait(site):
    _, p = dedans(site)
    pastille(site, "WTA")
    wta = [o for o in p if o["circuit"] == "WTA"]
    cartes(site, wta)
    pastille(site, "ATP")
    cartes(site, [o for o in p if o["circuit"] in ("ATP", "WTA")])
    pastille(site, "ATP")
    filtrer(site, "Terre battue")
    cartes(site, [o for o in wta if o["surface"] == "Terre battue"])
    site.js("history.back()")
    cartes(site, wta)
    filtrer(site, "Gazon")
    site.js("[...document.querySelectorAll('.poses button')].find(b => b.textContent === 'Tout effacer').click()")
    cartes(site, p)
    assert not site.js("!!document.querySelector('.poses')")


def volet(nav):
    nav.js("document.querySelector('[aria-haspopup=dialog]').click()")
    attendre(nav, "!!document.querySelector('.volet')", "le volet")


def ecrire(nav, nom, valeur):
    """Taper dans un champ du volet, puis en sortir."""
    nav.js(f"(() => {{ const c = document.querySelector('.volet input:not([type=range])[aria-label={json.dumps(nom)}]'); c.value = {json.dumps(valeur)}; c.dispatchEvent(new Event('change', {{bubbles: true}})); }})()")


def marge(o):
    return round((o["cote"] / o["juste"] - 1) * 100, 1)


def test_une_plage_EXACTE_de_cote_et_de_marge(site):
    """Le site d'origine les avait, au centieme : les tranches toutes faites ne suffisent pas."""
    _, p = dedans(site)
    volet(site)
    ecrire(site, "Cote, au moins", "2,15")
    ecrire(site, "Cote, au plus", "2.85")
    l = [o for o in p if 2.15 <= round(o["cote"], 2) <= 2.85]
    cartes(site, l)
    ecrire(site, "Marge, au moins", "5")
    l = [o for o in l if marge(o) >= 5]
    cartes(site, l)
    assert propre(site.js("document.querySelector('.volet footer b').textContent")) == f"{len(l)} paris"
    assert [propre(x) for x in site.js("[...document.querySelectorAll('.poses .p')].map(b => b.textContent)")] == ["Cote 2.15 à 2.85", "Marge dès 5 %"]
    aller(site, "joueurs")
    assert propre(site.js("[...document.querySelectorAll('h2 small')].at(-1).textContent")) == str(len({o["joueur"] for o in l})), "et sur les autres pages"
    aller(site, "dashboard")
    site.js("document.querySelector('[aria-label=\"Retirer marge\"]').click()")
    cartes(site, [o for o in p if 2.15 <= round(o["cote"], 2) <= 2.85])


def test_le_curseur_se_glisse_au_clavier_et_la_page_suit(site):
    _, p = dedans(site)
    volet(site)
    site.js("document.querySelector('.volet [type=range][aria-label=\"Cote, au plus\"]').focus()")
    for _ in range(4):
        touche(site, "ArrowLeft", 37)
    haut = float(site.js("document.querySelector('.volet .n[aria-label=\"Cote, au plus\"]').value"))
    assert haut < max(o["cote"] for o in p)
    cartes(site, [o for o in p if round(o["cote"], 2) <= haut])


def test_des_dates_et_un_joueur(site):
    _, p = dedans(site)
    volet(site)
    ecrire(site, "Du", "2026-04-01")
    ecrire(site, "Au", "2026-06-30")
    l = [o for o in p if "2026-04-01" <= o["quand"][:10] <= "2026-06-30"]
    cartes(site, l)
    nom = max({o["joueur"] for o in l}, key=lambda n: sum(o["joueur"] == n for o in l))
    site.js(f"(() => {{ const c = document.querySelector('.volet [type=search]'); c.value = {json.dumps(nom.split()[0].lower())}; c.dispatchEvent(new Event('input', {{bubbles: true}})); }})()")
    attendre(site, f"[...document.querySelectorAll('.volet li b')].some(b => b.textContent === {json.dumps(nom)})", nom)
    site.js(f"[...document.querySelectorAll('.volet li button')].find(b => b.querySelector('b').textContent === {json.dumps(nom)}).click()")
    cartes(site, [o for o in l if o["joueur"] == nom])


@pytest.mark.parametrize("page", ["en-jeu", "a-venir"])
def test_les_paris_en_cours_et_a_venir_ont_les_memes_filtres(site, page):
    s, _ = dedans(site, page)
    if page == "a-venir":
        site.js("[...document.querySelectorAll('[role=radio]')].at(-1).click()")
    volet(site)
    ecrire(site, "Cote, au moins", "2")
    haut = lambda m: m["a"] if (m["a"]["marge"] or -99) >= (m["b"]["marge"] or -99) else m["b"]
    n = sum(round(o["cote"], 2) >= 2 for o in s["en_cours"]) if page == "en-jeu" else sum(round(haut(m)["prix"] or 0, 2) >= 2 for m in s["a_venir"])
    attendre(site, f"document.querySelector('.volet footer b').textContent.replace(/\\D/g, '') === '{n}'", f"{n} restent")
    if page == "en-jeu":
        assert site.js("document.querySelectorAll('.billet').length") == n
    aller(site, "dashboard")
    assert not site.js("!!document.querySelector('.poses')"), "chacun les siens"


@pytest.mark.parametrize("largeur", [1440, 1080, 390])
def test_le_volet_tient_dans_l_ecran(site, largeur):
    try:
        ecran(site, largeur, 800)
        for page in ("dashboard", "en-jeu", "a-venir"):
            dedans(site, page)
            volet(site)
            time.sleep(0.3)
            g, h, d, b = site.js("(() => { const r = document.querySelector('.volet').getBoundingClientRect(); return [r.left, r.top, innerWidth - r.right, innerHeight - r.bottom]; })()")
            assert min(g, h, d, b) >= -0.5, (page, g, h, d, b)
            assert site.js("(() => { const l = document.querySelector('.lignes'); return l.scrollWidth - l.clientWidth; })()") <= 0, page
    finally:
        ecran(site, 1440, 900)


# ── Le cone de chance ────────────────────────────────────────────────


PASTILLE_CONE = "[...document.querySelectorAll('.pp')].find(b => b.textContent.trim() === 'Cône').click()"


def test_le_cone_de_chance_est_celui_de_PYTHON(site):
    from calculs import bande_du_hasard, preparer
    s, p = dedans(site)
    site.js(PASTILLE_CONE)
    attendre(site, "!!document.querySelector('.cone')", "le cone")
    os.environ["TENNETVIZ_DEMO"] = "1"
    from web.serveur import donnees  # noqa: F401 -- avant `data`
    import data
    b = bande_du_hasard(preparer(data._prepare_bets_data_cached(1, True, s["saisons"][0])))
    x, y, w = _boite(site)
    _souris(site, "mouseMoved", x + w * .5, y + 100)
    attendre(site, "document.querySelector('.infobulle')?.innerText.includes('9 fois sur 10')", "le cone dans la bulle")
    vu = propre(site.js("[...document.querySelectorAll('.infobulle dd')].at(-1).textContent"))
    k = round(.5 * (len(p) - 1))
    site.js("localStorage.clear()")
    assert vu in [f"{ecrit(b['bas'].iloc[i])} à {ecrit(b['haut'].iloc[i])}" for i in range(k - 2, k + 3)], vu


def test_le_cone_ne_se_montre_que_DEMANDE_et_le_choix_dure(site):
    dedans(site)
    assert not site.js("!!document.querySelector('.cone')"), "cache par defaut"
    haut = "Math.max(...[...document.querySelectorAll('.cadre .gr text')].map(t => +t.textContent.replace(/\\D/g, '')))"
    sans = site.js(haut)
    site.js(PASTILLE_CONE)
    attendre(site, "document.querySelectorAll('.cone').length === 2", "le cone")
    attendre(site, f"{haut} > {sans}", "l'echelle lui fait de la place")
    dedans(site)
    assert site.js("document.querySelectorAll('.cone').length") == 2, "le choix dure"
    site.js(PASTILLE_CONE)
    attendre(site, f"!document.querySelector('.cone') && {haut} === {sans}", "la courbe reprend toute la hauteur")
    site.js("localStorage.clear()")


def test_les_filtres_suivent_sur_les_pages_d_analyse(site):
    _, p = dedans(site)
    pastille(site, "Doubles")
    l = [o for o in p if o["circuit"] == "Doubles"]
    aller(site, "paris")
    assert propre(site.js("document.querySelector('.bilan').textContent")) .startswith(f"{len(l)} paris, {ecrit(gain(l))}")
    aller(site, "joueurs")
    assert propre(site.js("[...document.querySelectorAll('h2 small')].at(-1).textContent")) == str(len({o["joueur"] for o in l}))
    pastille(site, "Doubles")
    aller(site, "dashboard")
    cartes(site, p)


def test_les_derniers_jours(site):
    from datetime import date, timedelta
    s, p = dedans(site)
    depuis = (date.fromisoformat(s["maintenant"][:10]) - timedelta(days=29)).isoformat()
    pastille(site, "30 j")
    cartes(site, [o for o in p if o["quand"][:10] >= depuis])
    pastille(site, "Tout")
    cartes(site, p)


def test_une_saison_finie_n_a_ni_direct_ni_7_jours(site):
    s, _ = dedans(site)
    avant = s["saisons"][1]
    pastille(site, "ATP")
    p = en_objets(lire(site, f"paris?saison={avant}"))
    choisir_dans(site, "Choisir une saison", f"Saison {avant}")
    cartes(site, p)
    assert not site.js("[...document.querySelectorAll('.filtres button')].some(b => /^(Tout|7 j)$/.test(b.textContent))")
    assert "En direct" not in site.js("document.querySelector('.liste').innerText")
    x = p[-1]["quand"][:10]
    assert site.js(JOUR).startswith(str(int(x[8:]))), "la liste s'ouvre sur le dernier jour joue"


def test_toutes_les_saisons_a_la_fois_sur_CHAQUE_page(site):
    """Deux mois de janvier, deux 3 mars : rien ne doit se confondre ni se figer."""
    dedans(site)
    p = en_objets(lire(site, "paris?saison=Toutes"))
    choisir_dans(site, "Choisir une saison", "Toutes les saisons")
    cartes(site, p)
    assert [r[2] for r in lignes(site)] == [ecrit(gain([o for o in p if o["circuit"] == k])) for k in ("ATP", "WTA", "Doubles")]
    for page in PAGES:
        aller(site, page)
        assert not re.search("NaN|undefined|Infinity", _tout_ouvrir(site)), page
        assert site.js("__erreurs") == [], page
    aller(site, "calendrier")
    assert site.js("document.querySelectorAll('.mois button').length") == len({o["quand"][:10] for o in p})


# ── Le dashboard : le tableau ────────────────────────────────────────


@pytest.mark.parametrize("nom", ["Compétition", "Surface", "Cote", "Mois", "Joueur", "Marge", "Tournoi", "Catégorie", "Tour", "Semaine", "Jour"])
def test_une_ligne_du_tableau_filtre_ce_qu_elle_annonce(site, nom):
    _, p = dedans(site)
    onglet(site, nom)
    avant = lignes(site)
    quoi, paris, gains = avant[1]
    site.js("document.querySelectorAll('tbody tr.clic')[1].click()")
    attendre(site, f"{CARTES}[3] === {json.dumps(paris.rsplit(' ', 1)[0])} && {CARTES}[0] === {json.dumps(gains)}", f"{quoi} : {paris}, {gains}")
    assert [r[0] for r in lignes(site)] == [r[0] for r in avant], "les autres lignes restent, pour comparer"
    site.js("document.querySelectorAll('tbody tr.clic')[1].click()")
    cartes(site, p)


def test_le_tableau_se_trie_et_se_deplie(site):
    _, p = dedans(site)
    onglet(site, "Joueur")
    assert len(lignes(site)) == 6
    site.js("[...document.querySelectorAll('thead button')].find(b => b.textContent === 'Gains').click()")
    par = {}
    for o in p:
        par[o["joueur"]] = par.get(o["joueur"], 0) + o["gain"]
    attendre(site, f"document.querySelector('tbody .nom b').textContent === {json.dumps(max(par, key=par.get))}", "le meilleur")
    site.js("[...document.querySelectorAll('.bt')].find(b => b.textContent.startsWith('Voir les')).click()")
    attendre(site, f"document.querySelectorAll('tbody tr.clic').length === {len(par)}", "tous les joueurs")


def test_les_derniers_paris_de_chaque_groupe(site):
    _, p = dedans(site)
    vus = site.js("[...document.querySelectorAll('tbody [role=img]')].map(e => e.ariaLabel)")
    for k, vu in zip(("ATP", "WTA", "Doubles"), vus, strict=True):
        g = sum(o["gain"] > 0 for o in [o for o in p if o["circuit"] == k][-10:])
        assert vu == f"{g} gagnés sur les 10 derniers", k


def test_toutes_les_colonnes_si_on_les_demande_et_le_choix_dure(site):
    _, p = dedans(site)
    assert site.js("document.querySelectorAll('thead th').length") == 4
    site.js("document.querySelector('.col').click()")
    attendre(site, "document.querySelectorAll('thead th').length === 8", "toutes les colonnes")
    mises = propre(site.js("[...document.querySelectorAll('tbody tr.clic')].at(0).cells[4].textContent"))
    assert mises == ecrit(sum(o["mise"] for o in p if o["circuit"] == "ATP"), signe=False)
    dedans(site)
    assert site.js("document.querySelectorAll('thead th').length") == 8
    site.js("document.querySelector('.col').click()")


# ── Calme au repos, vivant sous la souris ────────────────────────────


#: Combien de textes tiennent a l'ecran sans que ca devienne un fouillis. Avant de
#: les compter, le dashboard en montrait 156 et l'historique 231.
PLAFOND = {"dashboard": 105, "en-jeu": 130, "a-venir": 110, "paris": 150, "calendrier": 80, "joueurs": 85,
           "modele": 95, "bankroll": 60, "risque": 90, "sante": 65, "supervision": 110}
TEXTES = """(() => { let n = 0, petits = []; const w = document.createTreeWalker(document.querySelector('main'), NodeFilter.SHOW_TEXT);
    while (w.nextNode()) { const t = w.currentNode, e = t.parentElement; if (!t.data.trim() || e.closest('.cache, .bande') || getComputedStyle(e).visibility === 'hidden') continue;
        const g = document.createRange(); g.selectNodeContents(t); const b = g.getBoundingClientRect(); if (!b.width || b.top > innerHeight || b.bottom < 0) continue;
        n++; if (parseFloat(getComputedStyle(e).fontSize) < 15) petits.push(t.data.trim()); } return [n, petits]; })()"""


@pytest.mark.parametrize("page", PAGES)
def test_une_page_reste_LISIBLE(site, page):
    dedans(site, page)
    time.sleep(0.7)
    n, petits = site.js(TEXTES)
    assert n <= PLAFOND[page], f"{n} textes d'un coup"
    assert petits == [], "rien sous 15 px"


BULLE = "document.querySelector('.infobulle')?.innerText"


def _sur(nav, selecteur, k=0):
    """Poser la souris au milieu d'un element."""
    x, y = nav.js(f"(() => {{ const e = document.querySelectorAll({json.dumps(selecteur)})[{k}]; e.scrollIntoView({{block: 'center'}}); const b = e.getBoundingClientRect(); return [b.x + b.width / 2, b.y + b.height / 2]; }})()")
    _souris(nav, "mouseMoved", 2, 2)
    _souris(nav, "mouseMoved", x, y)


def test_survoler_un_groupe_pose_SA_courbe_sur_la_grande(site):
    _, p = dedans(site)
    _sur(site, "tbody tr.clic", 1)
    attendre(site, "document.querySelector('.nomf text')?.textContent.startsWith('WTA')", "la courbe de la WTA")
    assert propre(site.js("document.querySelector('.nomf text').textContent")) == "WTA " + ecrit(gain([o for o in p if o["circuit"] == "WTA"]))
    dit = propre(site.js(BULLE))
    assert "Mises " + ecrit(sum(o["mise"] for o in p if o["circuit"] == "WTA"), signe=False) in dit
    _souris(site, "mouseMoved", 2, 2)
    attendre(site, "!document.querySelector('.nomf') && !document.querySelector('.infobulle')", "tout revient")


def test_survoler_un_pari_le_montre_sur_la_courbe(site):
    dedans(site)
    _sur(site, ".liste .m.regle", 0)
    attendre(site, "!!document.querySelector('.cadre .cible')", "le point sur la courbe")
    attendre(site, "!!document.querySelector('.infobulle')", "et le reste dans la bulle")


def test_au_doigt_rien_ne_se_perd(site):
    """Pas de survol sur un telephone : les sets sont la d'office, et le reste s'ouvre en touchant."""
    try:
        ecran(site, 390, 844)
        dedans(site)
        assert not site.js("matchMedia('(hover: hover)').matches")
        attendre(site, "!!document.querySelector('.liste .m.regle .sets2')", "les sets sans survol")
        site.js("document.querySelector('.liste .m.regle').click()")
        attendre(site, "document.querySelectorAll('dialog .corps dd').length === 4", "mise, cote, prediction, marge")
        fermer(site)
    finally:
        ecran(site, 1440, 900)


@pytest.mark.parametrize("page,quoi", [("paris", "tbody tr.clic"), ("calendrier", ".mois button"), ("joueurs", "main circle[role=presentation]"), ("modele", "circle.pt"), ("calendrier", ".se")])
def test_chaque_page_repond_au_survol(site, page, quoi):
    dedans(site, page)
    attendre(site, f"document.querySelectorAll({json.dumps(quoi)}).length > 2", "de quoi survoler")
    time.sleep(0.4)
    _sur(site, quoi, 2)
    attendre(site, "!!document.querySelector('.infobulle')", "la bulle")
    cache = site.js("(() => { const b = document.querySelector('.infobulle').getBoundingClientRect(); return [b.left, b.top, innerWidth - b.right, innerHeight - b.bottom]; })()")
    assert min(cache) >= 0, "la bulle tient dans l'ecran"


# ── Le dashboard : la courbe et la liste ─────────────────────────────


def _boite(nav):
    return nav.js("(() => { const b = document.querySelector('.cadre svg').getBoundingClientRect(); return [b.x + 56, b.y, b.width - 72]; })()")


def _souris(nav, type_, x, y, buttons=0):
    nav.cdp("Input.dispatchMouseEvent", type=type_, x=x, y=y, button="left" if type_ != "mouseMoved" or buttons else "none",
            buttons=buttons, clickCount=0 if type_ == "mouseMoved" else 1)


def test_toucher_la_courbe_ouvre_CE_pari_dans_la_liste(site):
    _, p = dedans(site)
    x, y, w = _boite(site)
    _souris(site, "mouseMoved", x + w * .5, y + 100)
    attendre(site, "!!document.querySelector('.infobulle')", "le pari survole")
    k = round(.5 * (len(p) - 1))
    vu = propre(site.js("document.querySelector('.infobulle').innerText"))
    assert any(vu.startswith(p[i]["joueur"]) and "Total ce jour-là " + ecrit(gain(p[:i + 1])) in vu for i in range(k - 2, k + 3)), vu
    _souris(site, "mousePressed", x + w * .5, y + 100, 1)
    _souris(site, "mouseReleased", x + w * .5, y + 100)
    attendre(site, "!!document.querySelector('.liste [aria-current]') && document.querySelector('.liste .jour span').textContent !== 'Aujourd’hui'", "le pari ouvert")
    assert vu.startswith(site.js("document.querySelector('.liste [aria-current] .j b').textContent"))


def test_glisser_sur_la_courbe_choisit_une_periode(site):
    _, p = dedans(site)
    x, y, w = _boite(site)
    _souris(site, "mouseMoved", x + w * .4, y + 100)
    _souris(site, "mousePressed", x + w * .4, y + 100, 1)
    for k in range(1, 6):
        _souris(site, "mouseMoved", x + w * (.4 + .05 * k), y + 100, 1)
    _souris(site, "mouseReleased", x + w * .65, y + 100)
    attendre(site, "!!document.querySelector('[aria-label=\"Retirer la période\"]')", "la periode")
    assert 0.2 * len(p) < int(site.js(CARTES)[3].replace(" ", "")) < 0.3 * len(p)
    site.js("document.querySelector('[aria-label=\"Retirer la période\"]').click()")
    cartes(site, p)


def test_la_courbe_se_parcourt_au_clavier(site):
    _, p = dedans(site)
    site.js("document.querySelector('.cadre svg').focus()")
    for _ in range(3):
        touche(site, "ArrowLeft", 37)
    attendre(site, f"document.querySelector('.bulle b')?.textContent === {json.dumps(p[-3]['joueur'])}", p[-3]["joueur"])
    touche(site, "Enter", 13)
    attendre(site, f"document.querySelector('.liste [aria-current] .j b')?.textContent === {json.dumps(p[-3]['joueur'])}", "son pari")


def test_les_baisses_ne_viennent_que_si_on_les_demande(site):
    _, p = dedans(site)
    assert site.js("!!document.querySelector('.attendu')") and not site.js("!!document.querySelector('.creux')")
    site.js("[...document.querySelectorAll('.pp')].find(b => b.textContent.trim() === 'Baisses').click()")
    attendre(site, "!!document.querySelector('.creux')", "les baisses")
    c = haut = pire = 0
    for o in p:
        c += o["gain"]
        haut = max(haut, c)
        pire = min(pire, c - haut)
    assert propre(site.js("document.querySelector('text.pire').textContent")) == ecrit(pire)


def test_la_liste_du_jour_montre_le_direct_puis_ce_qui_vient(site):
    s, p = dedans(site)
    auj = s["maintenant"][:10]
    hier = {o["joueur"] for o in p[-40:]}
    vus = site.js("[...document.querySelectorAll('.liste .m:not(.regle) .j b')].map(b => b.textContent)")
    assert sorted(vus) == sorted(o["joueur"] for o in s["en_cours"] if o["commence"] or o["quand"][:10] == auj), hier
    if any(o["commence"] for o in s["en_cours"]):
        attendre(site, "!!document.querySelector('.liste .sets2 .pt')", "le score en direct")
    site.js("document.querySelector('[aria-label=\"Jour suivant\"]').click()")
    demain = min((o["quand"][:10] for o in s["en_cours"] if o["quand"][:10] > auj), default=None)
    if demain:
        n = sum(o["quand"][:10] == demain and not o["commence"] for o in s["en_cours"])
        attendre(site, f"document.querySelectorAll('.liste .m:not(.regle)').length === {n}", f"{n} paris demain")


def test_les_jours_passes_ont_leur_total_et_se_remontent(site):
    _, p = dedans(site)
    jours = {}
    for o in p:
        jours[o["quand"][:10]] = jours.get(o["quand"][:10], 0) + o["gain"]
    attendre(site, "document.querySelectorAll('.jourt b').length >= 6", "les jours")
    vus = [propre(t) for t in site.js("[...document.querySelectorAll('.jourt b')].map(e => e.textContent)")]
    assert vus == [ecrit(jours[j], 2) for j in sorted(jours, reverse=True)[:len(vus)]]
    site.js("document.querySelector('.dedans').scrollTop = 1e6")
    attendre(site, f"document.querySelectorAll('.jourt b').length > {len(vus)}", "la suite, toute seule")
    site.js("document.querySelector('[aria-label=\"Jour précédent\"]').click()")
    attendre(site, f"{JOUR} === 'Hier'", "la veille")


def test_une_carte_dit_ou_quand_qui_et_combien(site):
    s, p = dedans(site)
    vues = site.js("[...document.querySelectorAll('.liste .m')].map(m => [m.querySelector('.j b').textContent, m.querySelector('.ou span:not(.emo)').textContent, m.querySelector('.f b').textContent, m.querySelector('.f small').textContent, m.classList.contains('regle')])")
    # Un joueur peut avoir deux matchs le meme jour : une carte doit etre l'un des siens.
    attend = {}
    for o in s["en_cours"]:
        if not o["commence"]:
            attend.setdefault(o["joueur"], []).append((o["tournoi"], ecrit(o["possible"], 2), f"{ecrit(o['mise'], 2, False)} à {o['cote']:.2f}"))
    commences = {o["joueur"] for o in s["en_cours"] if o["commence"]}
    for nom, ou, montant, sous, regle in vues:
        if nom in attend and nom not in commences and not regle:
            assert (ou, propre(montant), propre(sous)) in attend[nom]
    dernier = p[-1]
    un = next(v for v in vues if v[4])
    assert un[0] == dernier["joueur"] and propre(un[2]) == ecrit(dernier["gain"], 2)
    site.js("document.querySelector('.liste .m.regle').click()")
    attendre(site, f"document.querySelector('dialog .moi')?.textContent === {json.dumps(dernier['joueur'])}", "un clic, et sa fiche")
    fermer(site)


def test_la_valeur_de_sortie_s_appelle_CASH_OUT(site):
    """Le mot du site d'origine et de l'exchange : « en sortant » ne disait rien."""
    s, _ = dedans(site)
    if not any(o["commence"] for o in s["en_cours"]):
        pytest.skip("aucun pari en direct a cette heure")
    attendre(site, "document.querySelector('.liste .vif .f small')?.textContent === 'cash out'", "sur le dashboard")
    aller(site, "en-jeu")
    attendre(site, "document.querySelector('.billet.vif .pied span')?.textContent === 'Cash out'", "et sur la carte")
    for page in ("dashboard", "en-jeu"):
        aller(site, page)
        assert "sortant" not in site.js("document.body.textContent"), page


def test_la_serie_en_cours(site):
    _, p = dedans(site)
    n = next((i for i, o in enumerate(reversed(p)) if (o["gain"] > 0) != (p[-1]["gain"] > 0)), len(p))
    vu = site.js("document.querySelector('.serie')?.textContent ?? ''")
    assert (n >= 3 and vu.startswith(str(n))) or (n < 3 and vu == "")


@pytest.mark.parametrize("gain_", [55.78, -20.53])
def test_un_pari_qui_se_regle_s_ANNONCE(site, gain_):
    """Le site le dit au moment ou ca arrive, sans qu'on recharge."""
    _, p = dedans(site)
    assert not site.js("!!document.querySelector('.an')"), "rien a l'ouverture : ces paris-la sont connus"
    site.js("""const vraie = window.fetch; window.fetch = async (u, o) => { const r = await vraie(u, o); const s = String(u); if (!s.includes('api/suivi') && !s.includes('api/paris')) return r;
        const d = await r.json(); if (s.includes('api/suivi')) d.en_cours.pop(); else { const c = d.colonnes, l = [...d.lignes.at(-1)]; l[c.indexOf('id')] = 'neuf'; l[c.indexOf('gain')] = %s; d.lignes.push(l); }
        return new Response(JSON.stringify(d), {status: 200, headers: {'content-type': 'application/json'}}); }""" % gain_)
    attendre(site, "!!document.querySelector('.an')", "l'annonce")
    assert propre(site.js("document.querySelector('.an .somme2').textContent")) == ecrit(gain_, 2)
    assert site.js("!!document.querySelector('.an .pluie')") == (gain_ > 0), "ca ne pleut que quand on gagne"
    time.sleep(2)
    assert site.js("document.querySelectorAll('.an').length") == 1, "une fois, pas a chaque lecture"
    site.js("document.querySelector('.an').click()")
    attendre(site, f"document.querySelector('dialog .moi')?.textContent === {json.dumps(p[-1]['joueur'])}", "sa fiche")
    fermer(site)
    assert site.js("__erreurs") == []


def test_les_emojis_ne_sont_pas_du_TEXTE(site):
    """Dans le style : ni dans ce qu'on copie, ni dans l'export, ni lus a voix haute."""
    for page in PAGES:
        aller(site, page) if page != "dashboard" else dedans(site)
        attendre(site, "document.querySelectorAll('.emo').length > 0 || document.title.startsWith('Historique')", page)
        assert not re.search("[\U0001F300-\U0001FAFF]", site.js("document.querySelector('main').textContent")), page
        assert site.js("[...document.querySelectorAll('.emo')].every(e => e.ariaHidden === 'true' && e.dataset.e)"), page


def test_le_tableau_passe_AVANT_mes_paris_sur_un_ecran_etroit(site):
    try:
        for largeur in (1080, 390):
            ecran(site, largeur, 844)
            dedans(site)
            assert site.js("document.querySelector('.tete').getBoundingClientRect().top < document.querySelector('.liste').getBoundingClientRect().top"), largeur
    finally:
        ecran(site, 1440, 900)


# ── Les autres pages ─────────────────────────────────────────────────


def tuiles(nav):
    """Les chiffres de la ligne sous le titre."""
    return [propre(x) for x in nav.js("[...document.querySelectorAll('main .faits b')].map(e => e.textContent)")]


def chercher(nav, texte):
    nav.js(f"(() => {{ const c = document.querySelector('main .champ'); c.value = {json.dumps(texte)}; c.dispatchEvent(new Event('input', {{bubbles: true}})); }})()")


TOUT_LU = ("document.body.innerText + [...document.querySelectorAll('[title],[aria-label]')]"
           ".map(e => (e.getAttribute('title') ?? '') + e.ariaLabel).join('\\n') + [...document.querySelectorAll('svg title')].map(t => t.textContent).join('\\n')")
PANNEAU = "document.querySelector('.panneau')"


@pytest.mark.parametrize("largeur", [1080, 390])
def test_sous_le_titre_trois_chiffres_au_plus_et_UNE_ligne(site, largeur):
    """Cinq chiffres de quatre couleurs qui cassent en deux lignes : des infos en vrac."""
    try:
        ecran(site, largeur, 844)
        dedans(site)
        for page in PAGES[1:]:
            aller(site, page)
            f = site.js("[...document.querySelectorAll('.faits > *')].map(e => [Math.round(e.getBoundingClientRect().top), e.children.length, e.scrollWidth - e.clientWidth])")
            assert len(f) <= 3 and len({y for y, _, _ in f}) <= 1, (page, f)
            assert all(n == 2 and d <= 0 for _, n, d in f), (page, "un nom, une valeur, rien de coupe")
    finally:
        ecran(site, 1440, 900)


def test_les_quatre_cartes_du_haut_ne_sont_que_sur_le_DASHBOARD(site):
    dedans(site)
    assert site.js("document.querySelectorAll('.k4 .k').length") == 4
    for page in PAGES[1:]:
        aller(site, page)
        assert not site.js("!!document.querySelector('.k4')"), page


def test_un_pari_en_cours_est_une_CARTE_comme_sur_le_site_d_origine(site):
    s, _ = dedans(site, "en-jeu")
    e = s["en_cours"]
    assert tuiles(site) == [ecrit(sum(o["mise"] for o in e), 2, False), ecrit(sum(o["possible"] for o in e), 2)]
    assert site.js("document.querySelector('h1 small').textContent") == str(len(e))
    vues = site.js("[...document.querySelectorAll('.billet')].map(b => [b.querySelector('.moi').textContent, [...b.querySelectorAll('dl div')].map(d => [...d.children].map(x => x.textContent)), b.querySelector('.pied:last-child b').textContent])")
    assert sorted(v[0] for v in vues) == sorted(o["joueur"] for o in e)
    for nom, lignes_, gain_ in vues:
        l = {k: propre(v) for k, v in lignes_}
        # Deux matchs le meme jour : la mise dit lequel.
        o = next(o for o in e if o["joueur"] == nom and ecrit(o["mise"], 2, False) == l["Mise"])
        assert list(l) == ["Pari sur", "Mise", "Cote", "Prédiction", "Marge"], "toujours les memes, au meme endroit"
        assert l["Pari sur"] == nom and l["Mise"] == ecrit(o["mise"], 2, False) and l["Cote"] == f"{o['cote']:.2f}"
        assert l["Marge"].startswith(ecrit(o["attendu"], 2) + " (") and propre(gain_) == ecrit(o["possible"], 2)


def test_les_cartes_se_rangent_par_circuit_ou_par_heure(site):
    s, _ = dedans(site, "en-jeu")
    e = s["en_cours"]
    assert site.js("[...document.querySelectorAll('.groupe h2')].map(h => [...h.childNodes].find(n => n.nodeType === 3 && n.data.trim()).data.trim())") == \
        [k for k in ("ATP", "WTA", "Doubles") if any(o["circuit"] == k for o in e)]
    assert site.js("[...document.querySelectorAll('.groupe small')].map(x => +x.textContent)") == [sum(o["circuit"] == k for o in e) for k in ("ATP", "WTA", "Doubles")]
    site.js("[...document.querySelectorAll('[role=radio]')].find(b => b.textContent === 'Par heure').click()")
    attendre(site, "/Aujourd’hui|Demain|En ce moment/.test(document.querySelector('.groupe h2').textContent)", "les jours")
    site.js("document.querySelector('.rangee .WTA').click()")
    attendre(site, f"document.querySelectorAll('.billet').length === {sum(o['circuit'] == 'WTA' for o in e)}", "la WTA seule")
    dedans(site, "en-jeu")
    assert site.js("document.querySelector('[role=radio][aria-checked=true]').textContent") == "Par heure", "le choix dure"
    site.js("localStorage.clear()")


def test_une_carte_ouvre_sa_fiche(site):
    s, _ = dedans(site, "en-jeu")
    nom = site.js("(() => { const b = document.querySelectorAll('.billet button')[3]; b.click(); return b.querySelector('.moi').textContent; })()")
    attendre(site, f"document.querySelector('dialog .corps .moi')?.textContent === {json.dumps(nom)}", nom)
    # Une fiche, pas un mur : le reste attend qu'on le demande.
    assert site.js("document.querySelector('dialog .corps').innerText.split('\\n').filter(x => x.trim()).length") <= 18
    assert site.js("document.querySelectorAll('dialog [aria-expanded=true]').length") == 0
    lui = next(o for o in s["en_cours"] if o["joueur"] == nom)
    assert propre(site.js("document.querySelector('dialog .res b').textContent")) == ecrit(lui["possible"], 2)
    fermer(site)


@pytest.mark.parametrize("page", ["en-jeu", "a-venir"])
def test_une_carte_se_souleve_sous_la_souris(site, page):
    dedans(site, page)
    attendre(site, "document.querySelectorAll('.billet').length > 2", "les cartes")
    _sur(site, ".billet", 1)
    attendre(site, "getComputedStyle(document.querySelectorAll('.billet')[1]).translate === '0px -4px'", "elle se souleve")
    assert site.js("getComputedStyle(document.querySelectorAll('.billet')[0]).translate") == "none"


def test_la_fiche_raconte_le_match(site):
    """Stats et points, MON joueur a gauche, qu'il ait gagne ou perdu."""
    _, p = dedans(site, "paris")
    vus = set()
    for rang, o in list(enumerate(reversed(p)))[:14]:
        f = site.js(f"fetch('/api/fiche?' + new URLSearchParams({json.dumps({k: str(o[k]) for k in ('id', 'tennet', 'circuit', 'match')})})).then(r => r.json())")["match"]
        sens = "perdu" if o["gain"] < 0 else "gagne"
        if sens in vus or not f["stats"] or not f["recit"]:
            continue
        vus.add(sens)
        site.js(f"document.querySelectorAll('tbody tr.clic')[{rang}].click()")
        attendre(site, f"document.querySelector('.panneau .noms b')?.textContent === {json.dumps(o['joueur'])}", o["joueur"])
        moi, lui = ("a", "b") if o["match"].startswith(o["joueur"] + " - ") else ("b", "a")
        L = site.js("[...document.querySelectorAll('.panneau .jeu dl div')].map(d => [d.querySelector('dt').textContent, ...[...d.querySelectorAll('dd b')].map(b => b.textContent)])")
        assert [x[0] for x in L] == [s["nom"] for s in f["stats"]]
        assert L[0][1:] == [str(f["stats"][0][moi]), str(f["stats"][0][lui])], "les points gagnes, dans le bon sens"
        n = int(moi == "b")
        for k, s in enumerate(sorted({j["set"] for j in f["recit"]["jeux"]})):
            J = [j for j in f["recit"]["jeux"] if j["set"] == s]
            site.js(f"document.querySelectorAll('.panneau .choix button')[{k}].click()")
            attendre(site, f"document.querySelectorAll('.panneau ol li').length === {len(J)}", f"set {s}")
            assert site.js("document.querySelectorAll('.panneau .pts .nous').length") == sum(q == n for j in J for q in j["points"])
            assert site.js("document.querySelectorAll('.panneau .pts .eux').length") == sum(q == 1 - n for j in J for q in j["points"])
            assert site.js("[...document.querySelectorAll('.panneau ol em')].filter(e => e.textContent === 'Break').length") == sum(j["break"] for j in J)
        # Le doigt sur la courbe : le jeu vise se montre dans la liste.
        site.js("document.querySelector('.panneau .elan svg').scrollIntoView({block: 'center'})")
        x, y, w = site.js("(() => { const b = document.querySelector('.panneau .elan svg').getBoundingClientRect(); return [b.x, b.y + 60, b.width]; })()")
        _souris(site, "mouseMoved", x + w * .02, y)
        attendre(site, "document.querySelectorAll('.panneau li.vise').length === 1", "le jeu sous la souris")
        _souris(site, "mouseMoved", 5, 5)
    assert vus == {"perdu", "gagne"}
    assert site.js("__erreurs") == []


@pytest.mark.parametrize("largeur", [360, 390])
def test_la_fiche_tient_sur_un_petit_telephone(site, largeur):
    try:
        ecran(site, largeur, 780)
        dedans(site)
        site.js("document.querySelector('.liste .m.regle').click()")
        attendre(site, "!!document.querySelector('dialog .jeu ol')", "le recit")
        time.sleep(0.5)
        larges = site.js("(() => { const d = document.querySelector('dialog'), L = d.getBoundingClientRect(); return [...d.querySelectorAll('.jeu *, .corps *')].filter(e => { const b = e.getBoundingClientRect(); return b.width && !e.closest('.choix, svg') && (b.right > L.right + 1 || b.left < L.left - 1); }).map(e => e.className?.baseVal ?? e.className); })()")
        assert larges == []
        x, t = site.js("(() => { const a = document.querySelector('dialog .x').getBoundingClientRect(), b = document.querySelector('dialog .sets2').getBoundingClientRect(); return [a.bottom, b.top]; })()")
        assert t >= x - 1, "la croix ne cache pas le score"
        fermer(site)
    finally:
        ecran(site, 1440, 900)


def test_la_fiche_garde_son_onglet_quand_la_minute_passe(site):
    dedans(site, "en-jeu")
    site.js("document.querySelectorAll('.billet button')[2].click()")
    attendre(site, "!!document.querySelector('dialog button.titre2')", "la fiche")
    site.js("[...document.querySelectorAll('dialog button.titre2')].at(-1).click()")
    attendre(site, "document.querySelectorAll('dialog .m').length > 3", "les mesures du modele")
    lus = "performance.getEntriesByType('resource').filter(e => e.name.includes('/api/suivi')).length"
    avant = site.js(lus)
    attendre(site, f"{lus} > {avant + 1}", "deux actualisations")
    assert site.js("document.querySelectorAll('dialog .m').length") > 3
    # Et sans jamais s'etre videe entre-temps : relue a chaque minute, elle clignotait.
    assert site.js("performance.getEntriesByType('resource').filter(e => e.name.includes('/api/fiche')).length") == 1
    fermer(site)


LUS = "performance.getEntriesByType('resource').filter(e => e.name.includes('/api/suivi')).length"


def test_la_minute_ne_replie_pas_la_liste_qu_on_lit(site):
    """Elle revenait a trente matchs a chaque actualisation, la suite a redemander."""
    s, _ = dedans(site, "a-venir")
    site.js("document.querySelectorAll('main [role=radio]')[2].click()")
    assert len(s["a_venir"]) > 40
    for _ in range(3):
        site.js("scrollTo(0, 1e6)")
        time.sleep(0.3)
    assert site.js("document.querySelectorAll('.billet').length") == len(s["a_venir"])
    ou, avant = site.js("scrollY"), site.js(LUS)
    attendre(site, f"{LUS} > {avant + 1}", "deux actualisations")
    time.sleep(0.2)
    assert site.js("document.querySelectorAll('.billet').length") > 30 and abs(site.js("scrollY") - ou) < 400
    # Changer de vue, si : on repart du debut.
    site.js("scrollTo(0, 0)")
    site.js("document.querySelectorAll('main [role=radio]')[0].click()")
    site.js("document.querySelectorAll('main [role=radio]')[2].click()")
    time.sleep(0.2)
    assert site.js("document.querySelectorAll('.billet').length") == 30


def test_un_pari_regle_ne_replie_pas_l_historique(site):
    dedans(site, "paris")
    for _ in range(4):
        site.js("scrollTo(0, 1e6)")
        time.sleep(0.3)
    n = site.js("document.querySelectorAll('tbody tr').length")
    assert n > 90
    site.js("""const vraie = window.fetch; window.fetch = async (u, o) => { const r = await vraie(u, o); const s = String(u); if (!s.includes('api/suivi') && !s.includes('api/paris')) return r;
        const d = await r.json(); if (s.includes('api/suivi')) d.en_cours.pop(); else { const l = [...d.lignes.at(-1)]; l[d.colonnes.indexOf('id')] = 'neuf'; d.lignes.push(l); }
        return new Response(JSON.stringify(d), {status: 200, headers: {'content-type': 'application/json'}}); }""")
    attendre(site, "!!document.querySelector('.an')", "un pari se regle")
    assert site.js("document.querySelectorAll('tbody tr').length") >= n - 2
    site.js("scrollTo(0, 0)")
    pastille(site, "WTA")
    time.sleep(0.3)
    assert site.js("document.querySelectorAll('tbody tr').length") < n / 2, "un filtre, lui, repart du haut"


def test_deux_lignes_identiques_ne_figent_RIEN(site):
    """Un pari place en deux fois : la base fictive n'en a pas, la vraie si."""
    s, _ = dedans(site, "en-jeu")
    site.js("""const vraie = window.fetch; window.fetch = async (u, o) => { const r = await vraie(u, o); if (!String(u).includes('api/suivi')) return r;
        const d = await r.json(); d.en_cours.push({...d.en_cours[0]}); d.a_venir.push({...d.a_venir[0]});
        return new Response(JSON.stringify(d), {status: 200, headers: {'content-type': 'application/json'}}); }""")
    attendre(site, f"document.querySelectorAll('.billet').length === {len(s['en_cours']) + 1}", "le pari en double")
    aller(site, "a-venir")
    assert site.js("[...document.querySelectorAll('[role=radio] small')].at(-1).textContent") == str(len(s["a_venir"]) + 1)
    aller(site, "dashboard")
    assert site.js("__erreurs") == []


def test_les_opportunites_sont_celles_du_ROBOT(site):
    s, _ = dedans(site, "a-venir")
    bons = [m for m in s["a_venir"] if m["a"]["ok"] or m["b"]["ok"]]
    libres = [m for m in bons if not m["parie"]]
    assert site.js("[...document.querySelectorAll('[role=radio] small')].map(x => +x.textContent)") == [len(bons), len(libres), len(s["a_venir"])]
    for k, l in ((0, bons), (1, libres)):
        site.js(f"document.querySelectorAll('main [role=radio]')[{k}].click()")
        site.js("scrollTo(0, 0)")
        attendre(site, f"document.querySelectorAll('.billet').length >= {min(30, len(l))}", f"{len(l)} matchs")
        while site.js("[...document.querySelectorAll('.bt')].some(b => b.textContent === 'Voir la suite')"):
            site.js("[...document.querySelectorAll('.bt')].find(b => b.textContent === 'Voir la suite').click()")
            time.sleep(0.2)
        assert site.js("document.querySelectorAll('.billet').length") == len(l)
    fort = max(libres, key=lambda m: max(m["a"]["marge"], m["b"]["marge"]))
    choisir_dans(site, "Ranger", "Par marge")
    meilleur = max((fort["a"], fort["b"]), key=lambda c: c["marge"])["nom"]
    attendre(site, f"document.querySelector('.billet .moi').textContent === {json.dumps(meilleur)}", meilleur)


def test_l_historique_cherche_et_montre_la_fiche(site):
    _, p = dedans(site, "paris")
    nom = p[-1]["joueur"]
    chercher(site, nom.upper())
    n = sum(nom in o["match"] for o in p)
    attendre(site, f"parseInt(document.querySelector('.bilan').textContent) === {n}", f"{n} paris")
    site.js("document.querySelector('tbody tr.clic').click()")
    attendre(site, f"{PANNEAU}.querySelector('.moi').textContent === {json.dumps(nom)}", nom)
    assert propre(site.js(PANNEAU + ".querySelector('.res b').textContent")) == ecrit(p[-1]["gain"], 2)


def test_les_jours_de_l_historique_ont_LEUR_total_meme_coupes(site):
    """La liste s'arrete au 60e pari, parfois au milieu d'un jour : le total du jour reste entier."""
    _, p = dedans(site, "paris")
    jours = {}
    for o in p:
        jours[o["quand"][:10]] = jours.get(o["quand"][:10], 0) + o["gain"]
    vus = [propre(t) for t in site.js("[...document.querySelectorAll('tr.gr .jour b:last-child')].map(e => e.textContent)")]
    assert len(vus) > 5 and vus == [ecrit(jours[j], 2) for j in sorted(jours, reverse=True)[:len(vus)]]


def test_le_tableau_croise_mene_a_SES_paris(site):
    _, p = dedans(site, "paris")
    onglet(site, "Tableau croisé")
    attendre(site, "document.querySelectorAll('td button').length > 4", "les cases")
    cases = site.js("[...document.querySelectorAll('td button')].map(b => [b.dataset.case, b.textContent])")
    for case, vu in cases:
        surface, circuit = case.split("|")
        assert propre(vu) == ecrit(gain([o for o in p if o["surface"] == surface and o["circuit"] == circuit])), case
    surface, circuit = cases[1][0].split("|")
    site.js("document.querySelectorAll('td button')[1].click()")
    n = sum(o["surface"] == surface and o["circuit"] == circuit for o in p)
    attendre(site, f"parseInt(document.querySelector('.bilan')?.textContent) === {n}", f"{n} paris")


def test_ce_qui_ressort_dit_aussi_ce_que_le_hasard_ferait(site):
    dedans(site, "paris")
    onglet(site, "Ce qui ressort")
    attendre(site, "/le hasard permet/.test(document.querySelector('main').innerText)", "l'avertissement")
    n = int(re.search(r"(\d+) groupes? sur", propre(site.js("document.querySelector('main .note').textContent"))).group(1))
    vus = [propre(x) for x in site.js("[...document.querySelectorAll('tbody tr.clic')].map(r => r.cells[1].textContent)")]
    assert len(vus) == n and all(int(v.replace(" ", "")) >= 30 for v in vus)


def test_un_jour_du_calendrier_s_ouvre_a_cote(site):
    _, p = dedans(site, "calendrier")
    jour = p[len(p) // 2]["quand"][:10]
    l = [o for o in p if o["quand"].startswith(jour)]
    rang = sorted({o["quand"][:10] for o in p}).index(jour)
    site.js(f"document.querySelectorAll('.mois button')[{rang}].click()")
    attendre(site, f"document.querySelectorAll('.panneau .rp').length === {len(l)}", f"{len(l)} paris")
    assert propre(site.js("document.querySelector('.panneau .somme').textContent")) == ecrit(gain(l))
    assert site.js("document.querySelectorAll('.sem b').length") == 7


def test_un_joueur_et_son_passe(site):
    _, p = dedans(site, "joueurs")
    noms = {o["joueur"] for o in p}
    assert propre(site.js("[...document.querySelectorAll('h2 small')].at(-1).textContent")) == str(len(noms))
    nom = max(noms, key=lambda n: gain([o for o in p if o["joueur"] == n]))
    chercher(site, nom)
    attendre(site, f"document.querySelector('tbody tr.clic .nom').textContent === {json.dumps(nom)}", nom)
    site.js("document.querySelector('tbody tr.clic').click()")
    l = [o for o in p if o["joueur"] == nom]
    attendre(site, f"document.querySelectorAll('.panneau .rp').length === {len(l)}", f"{len(l)} paris")
    assert propre(site.js("document.querySelector('.panneau .res b').textContent")) == ecrit(gain(l)) == tuiles(site)[1]


def test_la_calibration_dit_les_notes_de_PYTHON(site):
    os.environ["TENNETVIZ_DEMO"] = "1"
    from web.serveur import donnees  # noqa: F401 -- avant `data` : il choisit son hote, sans Streamlit
    import data
    from calculs import notes_du_modele, pour_le_modele, preparer
    s, _ = dedans(site, "modele")
    n = notes_du_modele(pour_le_modele(preparer(data._prepare_bets_data_cached(1, True, s["saisons"][0]))))
    assert tuiles(site) == [f"{n['annonce']:.1f} %".replace(".", ","), f"{n['observe']:.1f} %".replace(".", ","),
                            f"{n['brier']:.4f}".replace(".", ",")]


def test_le_risque_retrouve_la_pire_baisse(site):
    _, p = dedans(site, "risque")
    c = haut = pire = 0
    for o in p:
        c += o["gain"]
        haut = max(haut, c)
        pire = min(pire, c - haut)
    assert tuiles(site)[0] == ecrit(pire)
    attendre(site, "document.querySelectorAll('.reg dd').length === 5", "la projection")


def test_les_machines_onglet_par_onglet(site):
    dedans(site, "sante")
    c, k = lire(site, "cotes"), lire(site, "collecte")
    onglet(site, "Cotes OrbitX")
    attendre(site, "document.querySelectorAll('article').length > 0", "les carnets")
    vus = site.js("[...document.querySelectorAll('.rangee small')].map(x => +x.textContent)")
    assert vus == [sum(not m["commence"] for m in c["marches"]), sum(m["commence"] for m in c["marches"]), sum(m["a"]["ok"] or m["b"]["ok"] for m in c["marches"])]
    site.js("[...document.querySelectorAll('.p')].find(b => b.textContent.startsWith('Occasions')).click()")
    n = sum((m["a"]["ok"] or m["b"]["ok"]) and not m["commence"] for m in c["marches"])
    attendre(site, f"document.querySelectorAll('article').length === {n}", f"{n} occasions")
    onglet(site, "Collecte du direct")
    attendre(site, f"document.querySelectorAll('tbody')[0]?.rows.length === {min(14, len(k['jours']))}", "le bilan")
    hors = sum(j[i["cle"]]["verdict"] == "hors_seuil" for j in k["jours"] for i in k["indicateurs"])
    assert site.js("document.querySelectorAll('tbody')[0].querySelectorAll('td.r').length") == hors
    site.js("document.querySelectorAll('tbody')[1].rows[0].click()")
    attendre(site, "!!document.querySelector('dialog .boites')", "le match collecte")
    fermer(site)
    site.js("[...document.querySelectorAll('[role=tab]')].at(-1).click()")
    j = lire(site, "couverture?debut=2026-01-01")["joueurs"]
    attendre(site, f"document.querySelector('.ct [role=radio] small')?.textContent === '{sum(not x['trouves'] for x in j)}'", "les joueurs jamais trouves")
    assert tuiles(site)[0] == f"{sum(x['trouves'] for x in j) / sum(x['matchs'] for x in j) * 100:.1f} %".replace(".", ",")


@pytest.mark.parametrize("page,rang", [("en-jeu", ".billet button"), ("a-venir", ".billet button"),
                                       ("paris", "tbody tr.clic"), ("calendrier", ".mois button"), ("joueurs", "tbody tr.clic")])
def test_au_telephone_la_fiche_glisse_par_dessus(site, page, rang):
    try:
        ecran(site, 390, 844)
        dedans(site, page)
        attendre(site, f"!!document.querySelector('{rang}')", "la liste")
        assert not site.js("!!document.querySelector('.panneau, dialog')")
        site.js(f"document.querySelector('{rang}').click()")
        attendre(site, "!!document.querySelector('dialog[open] .corps')", "la fiche")
        fermer(site)
    finally:
        ecran(site, 1440, 900)


def _tout_ouvrir(nav):
    """Chaque onglet, chaque rangee : ce qui est cache doit tenir aussi. Rend tout ce qui s'est lu."""
    lu = []
    n = nav.js("document.querySelectorAll('main [role=tab]').length")
    for k in range(n if n < 12 else 0):
        nav.js(f"document.querySelectorAll('main [role=tab]')[{k}]?.click()")
        time.sleep(0.12)
        lu.append(nav.js(TOUT_LU))
    nav.js("[...document.querySelectorAll('main [aria-expanded=false]:not([aria-haspopup])')].slice(0, 12).forEach(b => b.click())")
    time.sleep(0.35)
    return "\n".join([*lu, nav.js(TOUT_LU)])


def test_toutes_les_pages_tiennent_quand_il_n_y_a_RIEN(site):
    _, p = dedans(site)
    # Un pari seul, puis plus aucun : on y va par la periode, un jour sans pari.
    joues = {o["quand"][:10] for o in p}
    from datetime import date, timedelta
    j = date.fromisoformat(p[0]["quand"][:10])
    while j.isoformat() in joues:
        j += timedelta(days=1)
    n = (j - date(1970, 1, 1)).days
    site.js(f"history.pushState({{per: [{n}, {n}], filtres: {{}}}}, ''); dispatchEvent(new PopStateEvent('popstate', {{state: {{per: [{n}, {n}], filtres: {{}}}}}}))")
    cartes(site, [])
    for page in ("paris", "calendrier", "joueurs", "modele", "bankroll", "risque", "dashboard"):
        aller(site, page)
        vu = _tout_ouvrir(site)
        assert len(vu) > 20 and not re.search("NaN|undefined|Infinity", vu), page
    assert site.js("__erreurs") == []


# ── Montrer le site a quelqu'un ──────────────────────────────────────


def test_les_euros_masques_le_sont_PARTOUT_et_le_choix_dure(site):
    dedans(site)
    site.js("document.querySelector('.bank').click()")
    attendre(site, "!!document.querySelector('.regle [role=switch]')", "les reglages")
    site.js("document.querySelector('.regle [role=switch]').click()")
    attendre(site, "localStorage.getItem('unites') === '1'", "les unites")
    for page in PAGES:
        aller(site, page)
        vu = _tout_ouvrir(site)
        assert "€" not in vu, (page, [l for l in vu.split("\n") if "€" in l][:3])
    site.cdp("Page.reload")
    time.sleep(0.4)
    aller(site, "dashboard")
    attendre(site, f"{CARTES}[0]?.endsWith('u')", "les unites, encore")
    _sur(site, "tbody tr.clic", 1)
    attendre(site, "!!document.querySelector('.infobulle')", "la bulle")
    assert "€" not in site.js(BULLE)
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
                petits = site.js("""[...document.querySelectorAll('main button, main a, main input:not([type=range]), .pouce a')].filter(b => !b.closest('.mois, .x, .phrase, .forme'))
                    .map(b => [b.innerText.slice(0, 20), b.getBoundingClientRect().height]).filter(x => x[1] && x[1] < 40)""")
                assert petits == [], page
        assert site.js("__erreurs") == []
    finally:
        ecran(site, 1440, 900)


def test_l_actualisation_garde_les_filtres_et_ce_qui_est_ouvert(site):
    _, p = dedans(site)
    pastille(site, "Doubles")
    onglet(site, "Mois")
    site.js("document.querySelector('.liste .m').click()")
    attendre(site, "!!document.querySelector('dialog .corps')", "sa fiche")
    lus = "performance.getEntriesByType('resource').filter(e => e.name.includes('/api/suivi')).length"
    avant = site.js(lus)
    attendre(site, f"{lus} > {avant + 1}", "deux actualisations")
    cartes(site, [o for o in p if o["circuit"] == "Doubles"])
    assert site.js("document.querySelector('[role=tab][aria-selected=true]').textContent") == "Mois"
    assert site.js("!!document.querySelector('dialog .corps')"), "la fiche est restee ouverte"
    fermer(site)


def _posee(nav):
    """Attendre que la page ne glisse plus sur son elan ; rend ou elle est."""
    y = nav.js("scrollY")
    for _ in range(40):
        time.sleep(0.12)
        y, avant = nav.js("scrollY"), y
        if y == avant:
            break
    return y


def _doigt(nav, x, y, dy):
    """Un vrai glissement du doigt, point par point. Rend de combien la PAGE a bouge."""
    avant = _posee(nav)
    nav.cdp("Input.dispatchTouchEvent", type="touchStart", touchPoints=[{"x": x, "y": y}])
    for i in range(1, 11):
        nav.cdp("Input.dispatchTouchEvent", type="touchMove", touchPoints=[{"x": x, "y": y + dy * i / 10}])
        time.sleep(0.012)
    nav.cdp("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])
    return _posee(nav) - avant


@pytest.mark.parametrize("page", PAGES)
def test_la_page_defile_AU_DOIGT_ou_qu_on_le_pose(site, page):
    """La page se bloquait sous « Mes paris », et aucun test ne le voyait : ils
    faisaient defiler par le code, jamais par le doigt."""
    try:
        ecran(site, 390, 844)
        dedans(site, page)
        time.sleep(0.8)
        reste = "document.documentElement.scrollHeight - innerHeight - scrollY"
        assert site.js(reste) > 100, "de quoi defiler"
        # Du haut, puis la ou la page finit : dessous, ce n'est jamais le meme bloc.
        for depart in (0, max(0, site.js("document.documentElement.scrollHeight") - 2400)):
            site.js(f"scrollTo(0, {depart})")
            time.sleep(0.15)
            for _ in range(5):
                if site.js(reste) < 60:
                    break
                quoi = site.js("(() => { const e = document.elementFromPoint(195, 560); return (e.closest('section, .ct, table, article')?.className ?? '') + ' ' + e.className; })()")
                assert _doigt(site, 195, 560, -260) > min(100, site.js(reste)), f"bloque sur : {quoi}"
        assert _doigt(site, 195, 300, 260) < -100, "et on remonte"
    finally:
        ecran(site, 1440, 900)


def _glisse(nav, x, y, dx, dy=0, lacher=True, pas=8):
    """Un geste de cote (ou en biais) ; sans lacher, pour voir ce qu'il annonce."""
    nav.cdp("Input.dispatchTouchEvent", type="touchStart", touchPoints=[{"x": x, "y": y}])
    for i in range(1, pas + 1):
        nav.cdp("Input.dispatchTouchEvent", type="touchMove", touchPoints=[{"x": x + dx * i / pas, "y": y + dy * i / pas}])
        time.sleep(0.016)
    if lacher:
        nav.cdp("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])


def _lacher(nav):
    nav.cdp("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])


@pytest.fixture
def telephone(site):
    ecran(site, 390, 844)
    dedans(site)
    site.js("localStorage.setItem('gestes', '1')")
    dedans(site)
    time.sleep(0.6)
    yield site
    site.js("localStorage.clear()")
    ecran(site, 1440, 900)


def _titre(nav, page):
    attendre(nav, f"document.title === {json.dumps(TITRES[page] + ', TeNNet')}", page)
    time.sleep(0.6)


def test_glisser_de_cote_change_de_page(telephone):
    _glisse(telephone, 300, 250, -180, lacher=False)
    assert telephone.js("document.querySelector('.cote.assez')?.textContent").strip() == "En cours", "on sait ou l'on va avant de lacher"
    _lacher(telephone)
    _titre(telephone, "en-jeu")
    _glisse(telephone, 300, 400, -180)
    _titre(telephone, "a-venir")
    _glisse(telephone, 90, 400, 180)
    _titre(telephone, "en-jeu")
    assert telephone.js("!document.querySelector('main > .tenu') && !document.querySelector('main > div').style.transform"), "la page est revenue a sa place"


def test_on_glisse_aussi_dans_le_VIDE_sous_une_page_courte(telephone):
    telephone.js("Object.assign(document.querySelector('main > div').style, {height: '120px', overflow: 'hidden', position: 'relative'})")
    assert telephone.js("document.elementFromPoint(300, 600).tagName") == "MAIN", "rien a cet endroit"
    assert telephone.js("document.documentElement.scrollHeight - innerHeight") <= 0, "et la page ne defile pas pour autant"
    avant = telephone.js("location.hash")
    _glisse(telephone, 300, 600, -180)
    attendre(telephone, f"location.hash !== {json.dumps(avant)}", "la page suivante")


def test_un_petit_geste_ou_un_geste_en_biais_ne_change_RIEN(telephone):
    _glisse(telephone, 220, 250, -40, pas=14)  # trop court
    time.sleep(0.4)
    assert telephone.js("location.hash") in ("", "#dashboard")
    _glisse(telephone, 260, 650, -120, -220)  # en biais : c'est un defilement
    assert _posee(telephone) > 80 and telephone.js("location.hash") in ("", "#dashboard")
    telephone.js("scrollTo(0, 0)")
    _glisse(telephone, 90, 250, 200)  # avant la premiere page, il n'y a rien
    time.sleep(0.4)
    assert telephone.js("location.hash") in ("", "#dashboard")


def test_ce_qui_defile_de_cote_garde_son_geste(telephone):
    y = telephone.js("(() => { const b = document.querySelector('.filtres').getBoundingClientRect(); return b.y + b.height / 2; })()")
    _glisse(telephone, 300, y, -180)
    time.sleep(0.5)
    assert telephone.js("document.querySelector('.filtres').scrollLeft") > 60 and telephone.js("location.hash") in ("", "#dashboard"), "la rangee de filtres"
    telephone.js("document.querySelector('.cadre svg').scrollIntoView({block: 'center'})")
    _posee(telephone)
    y = telephone.js("(() => { const b = document.querySelector('.cadre svg').getBoundingClientRect(); return b.y + b.height / 2; })()")
    _glisse(telephone, 300, y, -160)
    time.sleep(0.4)
    assert telephone.js("location.hash") in ("", "#dashboard"), "la courbe"


def test_tirer_vers_le_bas_actualise(telephone):
    lus = "performance.getEntriesByType('resource').filter(e => e.name.includes('/api/paris')).length"
    avant = telephone.js(lus)
    _glisse(telephone, 200, 200, 0, 60, pas=10)
    time.sleep(0.5)
    assert telephone.js(lus) == avant, "pas assez tire"
    _glisse(telephone, 200, 200, 0, 220, lacher=False)
    assert "Lâche" in telephone.js("document.querySelector('.tire').textContent")
    _lacher(telephone)
    attendre(telephone, f"{lus} > {avant}", "une relecture")
    attendre(telephone, "!document.querySelector('.tire')", "et l'indice s'en va")
    # Au milieu de la page, le meme geste ne fait que remonter.
    telephone.js("scrollTo(0, 700)")
    n = telephone.js(lus)
    assert _doigt(telephone, 200, 300, 260) < -100 and telephone.js(lus) == n


def test_dans_une_fiche_on_glisse_au_pari_suivant(telephone):
    telephone.js("document.querySelector('.liste .m').click()")
    attendre(telephone, "!!document.querySelector('dialog[open] .corps')", "la fiche")
    time.sleep(0.6)
    noms = telephone.js("[...document.querySelectorAll('.liste .m')].map(m => m.querySelector('.j b').textContent)")
    lui = "[...document.querySelectorAll('dialog .corps .moi')].at(-1).textContent"
    assert telephone.js(lui) == noms[0] and telephone.js("document.querySelector('.poignee small').textContent").startswith("1 sur ")
    _glisse(telephone, 300, 500, -170)
    attendre(telephone, f"{lui} === {json.dumps(noms[1])}", noms[1])
    time.sleep(0.4)
    _glisse(telephone, 90, 500, 170)
    attendre(telephone, f"{lui} === {json.dumps(noms[0])}", "et retour")
    time.sleep(0.4)
    assert telephone.js("location.hash") in ("", "#dashboard"), "la page dessous n'a pas bouge"
    _glisse(telephone, 200, 400, 0, 260)
    attendre(telephone, "!document.querySelector('dialog')", "tiree vers le bas, elle se ferme")


def test_l_appui_long_montre_la_bulle_sans_ouvrir(telephone):
    telephone.js("document.querySelector('.liste .m').scrollIntoView({block: 'center'})")
    _posee(telephone)
    x, y = telephone.js("(() => { const b = document.querySelector('.liste .m').getBoundingClientRect(); return [b.x + 60, b.y + 40]; })()")
    telephone.cdp("Input.dispatchTouchEvent", type="touchStart", touchPoints=[{"x": x, "y": y}])
    time.sleep(0.65)
    _lacher(telephone)
    time.sleep(0.3)
    assert "Marge" in telephone.js("document.querySelector('.infobulle')?.innerText ?? ''")
    assert not telephone.js("!!document.querySelector('dialog')"), "l'appui long ne vaut pas un clic"
    telephone.cdp("Input.dispatchTouchEvent", type="touchStart", touchPoints=[{"x": 20, "y": 500}])
    _lacher(telephone)
    attendre(telephone, "!document.querySelector('.infobulle')", "un toucher ailleurs, elle s'en va")


def test_l_ecran_d_attente(site):
    """Dans la page elle-meme, donc visible avant le premier script, et tant que la
    base n'a pas repondu."""
    brut = urllib.request.urlopen(site.adresse).read().decode()
    assert 'id="attente"' in brut and re.search(r"<style>\s*(/\*.*?\*/)?\s*html\s*{\s*background:\s*#0c1019", brut, re.S)
    dedans(site)
    assert site.js("document.querySelector('#attente').hidden && getComputedStyle(document.querySelector('#attente')).display === 'none'")
    # Une base qui tarde : deux secondes de plus a chaque lecture.
    n = site.cdp("Page.addScriptToEvaluateOnNewDocument", source="const v = fetch; window.fetch = async (u, o) => { if (/suivi|paris/.test(u)) await new Promise(r => setTimeout(r, 2000)); return v(u, o); };")
    try:
        site.cdp("Page.navigate", url=site.adresse + f"/?{time.time()}")
        time.sleep(1.4)
        assert site.js("!document.querySelector('#attente').hidden && !document.querySelector('main h1')")
        assert site.js("getComputedStyle(document.querySelector('#attente .un')).opacity") != "0"
        assert site.js("document.elementFromPoint(innerWidth / 2, innerHeight / 2).closest('#attente') !== null")
        attendre(site, "!!document.querySelector('main h1') && document.querySelector('#attente').hidden", "la page")
        attendre(site, "!!document.querySelector('.relit')", "la relecture se voit")
        attendre(site, "!document.querySelector('.relit')", "puis s'arrete")
    finally:
        site.cdp("Page.removeScriptToEvaluateOnNewDocument", identifier=n["identifier"])
    assert not site.js("!!document.querySelector('.an')"), "ce qui s'est regle en notre absence ne s'annonce pas comme si ca venait d'arriver"


def test_retoucher_l_onglet_remonte(telephone):
    telephone.js("scrollTo(0, 1200)")
    telephone.js("document.querySelector('.pouce a[aria-current]').click()")
    attendre(telephone, "scrollY === 0", "le haut")


def test_les_gestes_se_disent_UNE_fois(site):
    try:
        ecran(site, 390, 844)
        dedans(site)
        site.js("localStorage.clear()")
        dedans(site)
        attendre(site, "!!document.querySelector('.astuce')", "l'astuce")
        site.js("document.querySelector('.astuce button').click()")
        dedans(site)
        time.sleep(2)
        assert not site.js("!!document.querySelector('.astuce')")
        site.js("document.querySelector('.pouce button').click()")
        attendre(site, "document.querySelector('dialog')?.innerText.includes('Appui long')", "la liste reste dans le menu")
        fermer(site)
    finally:
        site.js("localStorage.clear()")
        ecran(site, 1440, 900)
    dedans(site)
    time.sleep(1.7)
    assert not site.js("!!document.querySelector('.astuce')"), "a la souris, rien"


def test_les_fleches_passent_d_une_fiche_a_l_autre(site):
    dedans(site, "en-jeu")
    noms = site.js("[...document.querySelectorAll('.billet .moi')].map(e => e.textContent)")
    site.js("document.querySelector('.billet button').click()")
    attendre(site, "!!document.querySelector('dialog .corps')", "la fiche")
    touche(site, "ArrowRight", 39)
    attendre(site, f"[...document.querySelectorAll('dialog .corps .moi')].at(-1).textContent === {json.dumps(noms[1])}", noms[1])
    fermer(site)


def test_le_site_s_installe_sur_l_ecran_d_accueil(site):
    dedans(site)
    m = json.loads(urllib.request.urlopen(site.adresse + "/manifest.webmanifest").read())
    assert m["display"] == "standalone" and {s["url"].split("#")[1] for s in m["shortcuts"]} <= set(PAGES)
    icones = [x["src"] for x in [*m["icons"], *(i for r in m["shortcuts"] for i in r["icons"])]] + ["icone-180.png"]
    for i in icones:
        assert not i.startswith("/"), "le site peut vivre dans un sous-dossier"
        assert urllib.request.urlopen(f"{site.adresse}/{i}").read(8) == b"\x89PNG\r\n\x1a\n", i


def test_apres_une_fiche_ou_le_volet_la_page_defile_encore(site):
    try:
        ecran(site, 390, 844)
        dedans(site)
        site.js("document.querySelector('.liste .m').click()")
        attendre(site, "!!document.querySelector('dialog[open] .corps')", "la fiche")
        site.js("document.querySelector('dialog .x').click()")
        attendre(site, "!document.querySelector('dialog')", "refermee")
        site.js("scrollTo(0, 0)")
        assert _doigt(site, 195, 600, -260) > 100, "apres la fiche"
        site.js("scrollTo(0, 0)")
        volet(site)
        time.sleep(0.3)
        haut = site.js("document.querySelector('.lignes').scrollTop")
        _doigt(site, 60, 600, -200)
        assert site.js("document.querySelector('.lignes').scrollTop") > haut, "le volet defile, lui aussi"
        site.js("document.querySelector('.volet .voir').click()")
        attendre(site, "!document.querySelector('.volet')", "le volet referme")
        site.js("scrollTo(0, 0)")
        assert _doigt(site, 195, 600, -260) > 100, "apres le volet"
    finally:
        ecran(site, 1440, 900)


def test_au_telephone_on_atteint_le_tableau(site):
    """La liste des paris ne se rallonge pas toute seule : sinon, rien dessous n'existe."""
    try:
        ecran(site, 390, 844)
        dedans(site)
        haut = site.js("document.documentElement.scrollHeight")
        for _ in range(4):
            site.js("scrollTo(0, 1e6)")
            time.sleep(0.2)
        assert site.js("document.documentElement.scrollHeight") == haut
        assert site.js("document.querySelector('table').getBoundingClientRect().top < document.querySelector('.liste').getBoundingClientRect().top")
        assert site.js("document.querySelector('tbody tr:last-child').getBoundingClientRect().bottom") < 844
        assert len(site.js("[...document.querySelectorAll('.pouce a, .pouce button')].map(e => e.textContent)")) == 4
    finally:
        ecran(site, 1440, 900)


# ── Se lire ──────────────────────────────────────────────────────────


def _luminance(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, v, b = (x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c)
    return .2126 * r + .7152 * v + .0722 * b


#: Chaque texte visible : sa couleur, et ou il est.
NOEUDS = """(() => { const L = [], w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    while (w.nextNode()) { const t = w.currentNode, e = t.parentElement; if (!t.data.trim() || e.closest('.cache, .bande, script, style')) continue;
        const s = getComputedStyle(e); if (s.visibility === 'hidden') continue; const g = document.createRange(); g.selectNodeContents(t); const b = g.getBoundingClientRect();
        if (b.width < 2 || b.top < 0 || b.left < 0 || b.bottom > innerHeight || b.right > innerWidth) continue; let o = 1; for (let q = e; q; q = q.parentElement) o *= +getComputedStyle(q).opacity; if (o < .05) continue;
        const c = e.namespaceURI.includes('svg') ? s.fill : s.color, m = c.match(/[\\d.]+/g).map(Number); L.push([t.data.trim().slice(0, 24), c.startsWith('color(') ? m.slice(0, 3).map(v => v * 255) : m.slice(0, 3), (m[3] ?? 1) * o, b.x, b.y + b.height * .2, b.width, b.height * .6]); }
    return L; })()"""
LIRE = """(async () => { const L = %s, i = new Image(); i.src = 'data:image/png;base64,%s'; await i.decode(); const k = document.createElement('canvas'); k.width = i.width; k.height = i.height; const x = k.getContext('2d'); x.drawImage(i, 0, 0);
    const lum = c => { const f = c.map(v => (v /= 255, v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4)); return .2126 * f[0] + .7152 * f[1] + .0722 * f[2]; };
    return L.map(([t, c, a, X, Y, W, H]) => { const d = x.getImageData(X | 0, Y | 0, Math.max(1, W | 0), Math.max(1, H | 0)).data, R = [];
        for (let n = 0; n < d.length; n += 28) { const f = [d[n], d[n + 1], d[n + 2]], p = lum(c.map((v, i) => v * a + f[i] * (1 - a))), q = lum(f); R.push((Math.max(p, q) + .05) / (Math.min(p, q) + .05)); }
        return [t, R.sort((m, n) => m - n)[Math.floor(R.length * .1)]]; }).filter(([, r]) => r < 4.45).map(([t, r]) => t + ' ' + r.toFixed(2)); })()"""


@pytest.mark.parametrize("page", PAGES)
def test_le_contraste_REEL_sous_chaque_texte(site, page):
    """Pas la couleur prevue : les pixels, degrades et teintes compris. La page est
    photographiee sans ses textes, et on lit ce qu'il y a derriere chacun."""
    dedans(site, page)
    _souris(site, "mouseMoved", 2, 2)
    time.sleep(1.2)
    L = site.js(NOEUDS)
    assert len(L) > 30
    site.js("(() => { const s = document.createElement('style'); s.id = 'nu'; s.textContent = '* { color: transparent !important; transition: none !important; animation: none !important; } text { fill: transparent !important; stroke: transparent !important; } .emo { opacity: 0 !important; }'; document.head.append(s); })()")
    time.sleep(0.15)
    png = site.cdp("Page.captureScreenshot")["data"]
    site.js("document.querySelector('#nu').remove()")
    assert site.js(LIRE % (json.dumps(L), png)) == [], page




# ── La supervision ───────────────────────────────────────────────────


def _bouton(nav, debut):
    nav.js(f"[...document.querySelectorAll('main button')].find(b => b.textContent.trim().startsWith({json.dumps(debut)})).click()")


def test_la_supervision_dit_les_comptes_les_machines_et_les_journaux(site):
    dedans(site, "supervision")
    attendre(site, "document.querySelectorAll('.trio .compte').length === 3", "les trois comptes")
    assert "Carnet muet" in site.js("document.querySelector('.points').textContent")
    _bouton(site, "Ces derniers jours")
    attendre(site, "document.querySelectorAll('tbody tr.clic').length === 2", "les alertes")
    site.js("document.querySelector('tbody tr.clic').click()")
    attendre(site, "document.querySelector('dialog')?.textContent.includes('vérifier le disque')", "le détail")
    dedans(site, "supervision")
    attendre(site, "!!document.querySelector('.trio')", "la page")
    _bouton(site, "Journaux en direct")
    attendre(site, "document.querySelectorAll('.boite p').length === 60", "le journal")
    assert site.js("(() => { const b = document.querySelector('.boite'); return b.scrollHeight - b.scrollTop - b.clientHeight < 2; })()"), "la fin d'abord"
    assert site.js("document.querySelectorAll('.boite .erreur').length") > 0
    _bouton(site, "Problèmes du jour")
    attendre(site, "!!document.querySelector('li.erreur b')", "les problèmes groupés")
    assert site.js("__erreurs") == []


def test_sans_le_droit_ni_menu_ni_page(site):
    i = site.cdp("Page.addScriptToEvaluateOnNewDocument", source=(
        "const f = fetch; window.fetch = async (...a) => { const r = await f(...a); if (!String(a[0]).includes('api/session')) return r;"
        "const d = await r.json(); return new Response(JSON.stringify({ ...d, superviseur: false })); };"))["identifier"]
    try:
        site.cdp("Page.navigate", url=site.adresse + f"/?{time.time()}#supervision")
        attendre(site, "document.title === 'Dashboard, TeNNet' && !!document.querySelector('main h1')", "le dashboard a la place")
        assert not site.js("!!document.querySelector('[href=\"#supervision\"]')") and site.js("!!document.querySelector('[href=\"#sante\"]')")
    finally:
        site.cdp("Page.removeScriptToEvaluateOnNewDocument", identifier=i)
