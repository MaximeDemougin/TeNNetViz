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
PAGES = ["dashboard", "en-jeu", "a-venir", "direct", "paris", "calendrier", "joueurs", "modele", "risque", "sante"]
TITRES = dict(zip(PAGES, ["Dashboard", "Paris en cours", "Matchs à venir", "En direct", "Historique", "Calendrier", "Joueurs",
                         "Calibration", "Bankroll et risque", "Alertes"]))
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
    n = f"{abs(v):,.{d}f}".replace(",", " ").replace(".", ",")
    return ("−" if v < 0 else "+" if signe and float(n.replace(" ", "").replace(",", ".")) else "") + n + " €"


def gain(l):
    return sum(o["gain"] for o in l)


def cartes(nav, l):
    """Attendre que les quatre cartes disent ces paris-la, au centime du serveur."""
    veut = [f"{len(l):,}".replace(",", " "), ecrit(sum(o["mise"] for o in l), signe=False), ecrit(gain(l)),
            ecrit(sum(o["attendu"] for o in l))]
    attendre(nav, f"{CARTES}.join('|') === {json.dumps('|'.join(veut))}", " | ".join(veut) + f" (vu : {nav.js(CARTES)})")


def pastille(nav, texte):
    nav.js(f"[...document.querySelectorAll('.filtres button')].find(b => b.textContent.trim() === {json.dumps(texte)}).click()")


def onglet(nav, texte):
    nav.js(f"[...document.querySelectorAll('[role=tab]')].find(b => b.textContent === {json.dumps(texte)}).click()")
    attendre(nav, f"document.querySelector('[role=tab][aria-selected=true]').textContent === {json.dumps(texte)}", texte)


def lignes(nav):
    """[nom, paris, gains] de chaque ligne du tableau."""
    return [[propre(x) for x in r] for r in nav.js(
        "[...document.querySelectorAll('tbody tr')].map(r => [r.cells[0], r.cells[1], r.cells[5]].map(c => c?.textContent ?? ''))")]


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
        ["Total paris", "Mises totales", "Gains nets", "Gains attendus"]


def test_les_filtres_s_additionnent_et_RETOUR_les_defait(site):
    _, p = dedans(site)
    pastille(site, "WTA")
    wta = [o for o in p if o["circuit"] == "WTA"]
    cartes(site, wta)
    pastille(site, "ATP")
    cartes(site, [o for o in p if o["circuit"] in ("ATP", "WTA")])
    pastille(site, "ATP")
    choisir_dans(site, "Surface", "Terre battue")
    cartes(site, [o for o in wta if o["surface"] == "Terre battue"])
    site.js("history.back()")
    cartes(site, wta)
    choisir_dans(site, "Surface", "Gazon")
    pastille(site, "Effacer")
    cartes(site, p)
    assert not site.js("[...document.querySelectorAll('.filtres button')].some(b => b.textContent.trim() === 'Effacer')")


def test_les_filtres_suivent_sur_les_pages_d_analyse(site):
    _, p = dedans(site)
    pastille(site, "Doubles")
    l = [o for o in p if o["circuit"] == "Doubles"]
    aller(site, "paris")
    assert propre(site.js("document.querySelector('.bilan').textContent")) .startswith(f"{len(l)} paris, {ecrit(gain(l))}")
    aller(site, "joueurs")
    assert tuiles(site)[0] == str(len({o["joueur"] for o in l}))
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
    assert not site.js("!!document.querySelector('.liste .puces')")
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


@pytest.mark.parametrize("nom", ["Compétition", "Surface", "Cote", "Marge", "Tournoi", "Tour", "Mois", "Semaine", "Joueur"])
def test_une_ligne_du_tableau_filtre_ce_qu_elle_annonce(site, nom):
    _, p = dedans(site)
    onglet(site, nom)
    avant = lignes(site)
    quoi, paris, gains = avant[1]
    site.js("document.querySelectorAll('tbody tr')[1].click()")
    attendre(site, f"{CARTES}[0] === {json.dumps(paris)} && {CARTES}[2] === {json.dumps(gains)}", f"{quoi} : {paris}, {gains}")
    assert [r[0] for r in lignes(site)] == [r[0] for r in avant], "les autres lignes restent, pour comparer"
    site.js("document.querySelectorAll('tbody tr')[1].click()")
    cartes(site, p)


def test_le_tableau_se_trie_et_se_deplie(site):
    _, p = dedans(site)
    onglet(site, "Joueur")
    assert len(lignes(site)) == 8
    site.js("[...document.querySelectorAll('thead button')].find(b => b.textContent === 'Gains').click()")
    par = {}
    for o in p:
        par[o["joueur"]] = par.get(o["joueur"], 0) + o["gain"]
    attendre(site, f"document.querySelector('tbody tr').cells[0].textContent.trim() === {json.dumps(max(par, key=par.get))}", "le meilleur")
    site.js("document.querySelector('.suite').click()")
    attendre(site, f"document.querySelectorAll('tbody tr').length === {len(par)}", "tous les joueurs")


def test_la_forme_et_la_repartition(site):
    _, p = dedans(site)
    vus = site.js("[...document.querySelectorAll('.forme div')].map(d => d.textContent)")
    for k, vu in zip(("ATP", "WTA", "Doubles"), vus, strict=True):
        assert vu == "".join("G" if o["gain"] > 0 else "P" for o in [o for o in p if o["circuit"] == k][-14:]), k
    assert sum(site.js("[...document.querySelectorAll('.leg b')].map(b => parseInt(b.textContent))")) in (99, 100, 101)


# ── Le dashboard : la courbe et la liste ─────────────────────────────


def _boite(nav):
    return nav.js("(() => { const b = document.querySelector('.cadre svg').getBoundingClientRect(); return [b.x + 50, b.y, b.width - 64]; })()")


def _souris(nav, type_, x, y, buttons=0):
    nav.cdp("Input.dispatchMouseEvent", type=type_, x=x, y=y, button="left" if type_ != "mouseMoved" or buttons else "none",
            buttons=buttons, clickCount=0 if type_ == "mouseMoved" else 1)


def test_toucher_la_courbe_ouvre_CE_pari_dans_la_liste(site):
    _, p = dedans(site)
    x, y, w = _boite(site)
    _souris(site, "mouseMoved", x + w * .5, y + 100)
    attendre(site, "!!document.querySelector('.bulle')", "le pari survole")
    k = round(.5 * (len(p) - 1))
    vu = propre(site.js("document.querySelector('.bulle').textContent"))
    assert any(vu.startswith(p[i]["joueur"]) and vu.endswith(ecrit(gain(p[:i + 1]))) for i in range(k - 2, k + 3)), vu
    _souris(site, "mousePressed", x + w * .5, y + 100, 1)
    _souris(site, "mouseReleased", x + w * .5, y + 100)
    attendre(site, "!!document.querySelector('.liste [aria-expanded=true]') && document.querySelector('.liste .jour span').textContent !== 'Aujourd’hui'", "le pari ouvert")
    assert vu.startswith(site.js("document.querySelector('.liste [aria-expanded=true] .moi').textContent"))


def test_glisser_sur_la_courbe_choisit_une_periode(site):
    _, p = dedans(site)
    x, y, w = _boite(site)
    _souris(site, "mouseMoved", x + w * .4, y + 100)
    _souris(site, "mousePressed", x + w * .4, y + 100, 1)
    for k in range(1, 6):
        _souris(site, "mouseMoved", x + w * (.4 + .05 * k), y + 100, 1)
    _souris(site, "mouseReleased", x + w * .65, y + 100)
    attendre(site, "!!document.querySelector('[aria-label=\"Retirer la période\"]')", "la periode")
    assert 0.2 * len(p) < int(site.js(CARTES)[0].replace(" ", "")) < 0.3 * len(p)
    site.js("document.querySelector('[aria-label=\"Retirer la période\"]').click()")
    cartes(site, p)


def test_la_courbe_se_parcourt_au_clavier(site):
    _, p = dedans(site)
    site.js("document.querySelector('.cadre svg').focus()")
    for _ in range(3):
        touche(site, "ArrowLeft", 37)
    attendre(site, f"document.querySelector('.bulle b')?.textContent === {json.dumps(p[-3]['joueur'])}", p[-3]["joueur"])
    touche(site, "Enter", 13)
    attendre(site, f"document.querySelector('.liste [aria-expanded=true] .moi')?.textContent === {json.dumps(p[-3]['joueur'])}", "son pari")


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
    s, _ = dedans(site)
    auj = s["maintenant"][:10]
    vus = site.js("[...document.querySelectorAll('.liste .m:has(.h)')].filter(m => !m.innerText.includes('fini')).map(m => m.querySelector('.moi').textContent)")
    assert sorted(vus) == sorted(o["joueur"] for o in s["en_cours"] if o["commence"] or o["quand"][:10] == auj)
    direct = [o for o in s["en_cours"] if o["commence"]]
    if direct:
        attendre(site, "!!document.querySelector('.liste .sets .pt')", "le score en direct")
        assert site.js("document.querySelector('.liste [aria-expanded=true] .moi').textContent") == direct[0]["joueur"]
    site.js("document.querySelector('.pp.venir').click()")
    n = sum(not o["commence"] for o in s["en_cours"])
    attendre(site, f"document.querySelectorAll('.liste .m').length === {n}", f"{n} paris a venir")


def test_les_jours_passes_ont_leur_total_et_se_remontent(site):
    _, p = dedans(site)
    jours = {}
    for o in p:
        jours[o["quand"][:10]] = jours.get(o["quand"][:10], 0) + o["gain"]
    site.js("document.querySelector('.pp.finis').click()")
    attendre(site, "document.querySelectorAll('.jourt i').length >= 6", "les jours")
    vus = [propre(t) for t in site.js("[...document.querySelectorAll('.jourt i')].map(e => e.textContent)")]
    assert vus == [ecrit(jours[j], 2) for j in sorted(jours, reverse=True)[:len(vus)]]
    site.js("document.querySelector('.dedans').scrollTop = 1e6")
    attendre(site, f"document.querySelectorAll('.jourt i').length > {len(vus)}", "la suite, toute seule")
    site.js("document.querySelector('[aria-label=\"Jour précédent\"]').click()")
    attendre(site, f"{JOUR} === 'Hier'", "la veille")


def test_un_pari_s_ouvre_sur_place_puis_en_entier(site):
    _, p = dedans(site)
    site.js("document.querySelector('.pp.finis').click()")
    time.sleep(0.2)
    site.js("document.querySelector('.liste .m').click()")
    attendre(site, "!!document.querySelector('.liste .fiche')", "le pari ouvert")
    dernier = p[-1]
    vu = [propre(t) for t in site.js("[...document.querySelectorAll('.faits4 b')].map(b => b.textContent)")]
    assert vu[0] == ecrit(dernier["mise"], 2, False) and vu[1] == f"{dernier['cote']:.2f}"
    site.js("document.querySelector('.liste .fiche').click()")
    attendre(site, f"document.querySelector('dialog .moi')?.textContent === {json.dumps(dernier['joueur'])}", "sa fiche")
    fermer(site)


# ── Les autres pages ─────────────────────────────────────────────────


def tuiles(nav):
    return [propre(x) for x in nav.js("[...document.querySelectorAll('.k .n .cache')].map(e => e.textContent)")]


def chercher(nav, texte):
    nav.js(f"(() => {{ const c = document.querySelector('main .champ'); c.value = {json.dumps(texte)}; c.dispatchEvent(new Event('input', {{bubbles: true}})); }})()")


TOUT_LU = ("document.body.innerText + [...document.querySelectorAll('[title],[aria-label]')]"
           ".map(e => (e.getAttribute('title') ?? '') + e.ariaLabel).join('\\n') + [...document.querySelectorAll('svg title')].map(t => t.textContent).join('\\n')")
PANNEAU = "document.querySelector('.panneau')"


def test_les_paris_en_cours_et_la_fiche_du_pari_choisi(site):
    s, _ = dedans(site, "en-jeu")
    e = s["en_cours"]
    assert tuiles(site) == [str(len(e)), ecrit(sum(o["mise"] for o in e), 2, False),
                            ecrit(sum(o["possible"] for o in e), 2), ecrit(sum(o["attendu"] for o in e), 2)]
    noms = site.js("[...document.querySelectorAll('tbody tr.clic .moi')].map(q => q.textContent)")
    assert sorted(noms) == sorted(o["joueur"] for o in e)
    site.js("document.querySelectorAll('tbody tr.clic')[3].click()")
    attendre(site, f"{PANNEAU}.querySelector('.moi').textContent === {json.dumps(noms[3])}", noms[3])
    lui = next(o for o in e if o["joueur"] == noms[3])
    assert propre(site.js(PANNEAU + ".querySelector('.res b').textContent")) == ecrit(lui["possible"], 2)
    site.js("document.querySelector('.circuit.WTA').click()")
    attendre(site, f"{PANNEAU} && document.querySelectorAll('tbody tr.clic').length === {sum(o['circuit'] == 'WTA' for o in e)}", "la WTA seule")


def test_la_fiche_garde_son_onglet_quand_la_minute_passe(site):
    dedans(site, "en-jeu")
    site.js("[...document.querySelectorAll('.panneau [role=tab]')].at(-1).click()")
    attendre(site, "document.querySelectorAll('.panneau .m').length > 3", "les mesures du modele")
    lus = "performance.getEntriesByType('resource').filter(e => e.name.includes('/api/suivi')).length"
    avant = site.js(lus)
    attendre(site, f"{lus} > {avant + 1}", "deux actualisations")
    assert site.js("document.querySelectorAll('.panneau .m').length") > 3
    # Et sans jamais s'etre videe entre-temps : relue a chaque minute, elle clignotait.
    assert site.js("performance.getEntriesByType('resource').filter(e => e.name.includes('/api/fiche')).length") == 1


def test_deux_lignes_identiques_ne_figent_RIEN(site):
    """Un pari place en deux fois : la base fictive n'en a pas, la vraie si."""
    s, _ = dedans(site, "en-jeu")
    site.js("""const vraie = window.fetch; window.fetch = async (u, o) => { const r = await vraie(u, o); if (!String(u).includes('/api/suivi')) return r;
        const d = await r.json(); d.en_cours.push({...d.en_cours[0]}); d.a_venir.push({...d.a_venir[0]});
        return new Response(JSON.stringify(d), {status: 200, headers: {'content-type': 'application/json'}}); }""")
    attendre(site, f"document.querySelectorAll('tbody tr.clic').length === {len(s['en_cours']) + 1}", "le pari en double")
    aller(site, "a-venir")
    assert site.js("[...document.querySelectorAll('main [role=radio]')].at(-1).textContent") == f"Tous{len(s['a_venir']) + 1}"
    aller(site, "dashboard")
    assert site.js("__erreurs") == []


def test_les_opportunites_sont_celles_du_ROBOT(site):
    s, _ = dedans(site, "a-venir")
    bons = [m for m in s["a_venir"] if m["a"]["ok"] or m["b"]["ok"]]
    libres = [m for m in bons if not m["parie"]]
    assert tuiles(site)[:3] == [str(len(s["a_venir"])), str(len(bons)), str(len(libres))]
    for k, l in ((0, bons), (1, libres)):
        site.js(f"document.querySelectorAll('main [role=radio]')[{k}].click()")
        attendre(site, f"document.querySelectorAll('tbody tr.clic').length === {len(l)}", f"{len(l)} matchs")
    fort = max(libres, key=lambda m: max(m["a"]["marge"], m["b"]["marge"]))
    choisir_dans(site, "Ranger", "Par marge")
    meilleur = max((fort["a"], fort["b"]), key=lambda c: c["marge"])["nom"]
    attendre(site, f"document.querySelector('tbody tr.clic .gagne').textContent === {json.dumps(meilleur)}", meilleur)


def test_le_direct_montre_chaque_match_et_l_ouvre_a_cote(site):
    dedans(site, "direct")
    attendre(site, "!!document.querySelector('.panneau svg path.s')", "la courbe des cotes")
    d = lire(site, "direct")
    assert site.js("document.querySelectorAll('.match').length") == len(d["en_cours"]) + len(d["finis"])
    nom = site.js("(() => { const b = document.querySelectorAll('.match')[1]; b.click(); return b.querySelector('.n').textContent; })()")
    attendre(site, f"{PANNEAU}.querySelector('.affiche b').textContent === {json.dumps(nom)}", nom)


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
    cases = site.js("[...document.querySelectorAll('td button')].map(b => [b.title, b.firstChild.textContent])")
    for titre, vu in cases:
        surface, circuit = titre.split(" : ")[0].split(", ")
        assert propre(vu) == ecrit(gain([o for o in p if o["surface"] == surface and o["circuit"] == circuit])), titre
    surface, circuit = cases[1][0].split(" : ")[0].split(", ")
    site.js("document.querySelectorAll('td button')[1].click()")
    n = sum(o["surface"] == surface and o["circuit"] == circuit for o in p)
    attendre(site, f"parseInt(document.querySelector('.bilan')?.textContent) === {n}", f"{n} paris")


def test_ce_qui_ressort_dit_aussi_ce_que_le_hasard_ferait(site):
    dedans(site, "paris")
    onglet(site, "Ce qui ressort")
    attendre(site, "/le hasard permet/.test(document.querySelector('main').innerText)", "l'avertissement")
    n = int(re.search(r"(\d+) groupes? sur", propre(site.js("document.querySelector('main .note').textContent"))).group(1))
    vus = [propre(x) for x in site.js("[...document.querySelectorAll('tbody tr.clic')].map(r => r.cells[2].textContent)")]
    assert len(vus) == n and all(int(v.replace(" ", "")) >= 30 for v in vus)


def test_un_jour_du_calendrier_s_ouvre_a_cote(site):
    _, p = dedans(site, "calendrier")
    jour = p[len(p) // 2]["quand"][:10]
    l = [o for o in p if o["quand"].startswith(jour)]
    rang = sorted({o["quand"][:10] for o in p}).index(jour)
    site.js(f"document.querySelectorAll('.mois button')[{rang}].click()")
    attendre(site, f"document.querySelectorAll('.panneau .rang').length === {len(l)}", f"{len(l)} paris")
    assert propre(site.js("document.querySelector('.panneau .somme').textContent")) == ecrit(gain(l))
    semaine = [propre(x) for x in site.js("[...document.querySelectorAll('.sem b')].map(b => b.textContent)")]
    assert len(semaine) == 7


def test_un_joueur_et_son_passe(site):
    _, p = dedans(site, "joueurs")
    noms = {o["joueur"] for o in p}
    assert tuiles(site)[0] == str(len(noms))
    nom = max(noms, key=lambda n: gain([o for o in p if o["joueur"] == n]))
    chercher(site, nom)
    attendre(site, f"document.querySelector('tbody tr.clic .nom').textContent === {json.dumps(nom)}", nom)
    site.js("document.querySelector('tbody tr.clic').click()")
    l = [o for o in p if o["joueur"] == nom]
    attendre(site, f"document.querySelectorAll('.panneau .rang').length === {len(l)}", f"{len(l)} paris")
    assert propre(site.js("document.querySelector('.panneau .res b').textContent")) == ecrit(gain(l)) == tuiles(site)[2]


def test_la_calibration_dit_les_notes_de_PYTHON(site):
    os.environ["TENNETVIZ_DEMO"] = "1"
    from web.serveur import donnees  # noqa: F401 -- avant `data` : il choisit son hote, sans Streamlit
    import data
    from calculs import notes_du_modele, pour_le_modele, preparer
    s, _ = dedans(site, "modele")
    n = notes_du_modele(pour_le_modele(preparer(data._prepare_bets_data_cached(1, True, s["saisons"][0]))))
    assert tuiles(site) == [f"{n['observe']:.1f} %".replace(".", ","), f"{n['brier']:.4f}".replace(".", ","),
                            f"{n['logloss']:.4f}".replace(".", ","), f"{n['ece'] * 100:.1f} %".replace(".", ",")]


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
    assert tuiles(site)[:2] == [str(len(c["marches"])), str(sum(m["a"]["ok"] or m["b"]["ok"] for m in c["marches"]))]
    site.js("[...document.querySelectorAll('.p')].find(b => b.textContent === 'Occasions seulement').click()")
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
    attendre(site, f"document.querySelectorAll('.k .n .cache').length === 4 && document.querySelectorAll('.k .n .cache')[2].textContent === '{sum(not x['trouves'] for x in j)}'", "les joueurs jamais trouves")


@pytest.mark.parametrize("page,rang", [("en-jeu", "tbody tr.clic"), ("a-venir", "tbody tr.clic"), ("direct", ".match"),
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
    for page in ("paris", "calendrier", "joueurs", "modele", "risque", "dashboard"):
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
        if page == "direct":
            attendre(site, "!!document.querySelector('.match')", "les matchs")
        vu = _tout_ouvrir(site)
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
    onglet(site, "Tour")
    site.js("document.querySelector('.pp.finis').click()")
    time.sleep(0.2)
    site.js("document.querySelector('.liste .m').click()")
    lus = "performance.getEntriesByType('resource').filter(e => e.name.includes('/api/suivi')).length"
    avant = site.js(lus)
    attendre(site, f"{lus} > {avant + 1}", "deux actualisations")
    cartes(site, [o for o in p if o["circuit"] == "Doubles"])
    assert site.js("document.querySelector('[role=tab][aria-selected=true]').textContent") == "Tour"
    assert site.js("!!document.querySelector('.liste .fiche')"), "le pari est reste ouvert"


def test_au_telephone_on_atteint_le_tableau(site):
    """La liste des paris ne se rallonge pas toute seule : sinon, rien dessous n'existe."""
    try:
        ecran(site, 390, 844)
        dedans(site)
        for _ in range(4):
            site.js("scrollTo(0, 1e6)")
            time.sleep(0.2)
        assert site.js("document.documentElement.scrollHeight") < 4500
        assert site.js("document.querySelector('.leg').getBoundingClientRect().bottom") < 844
        assert len(site.js("[...document.querySelectorAll('.pouce a, .pouce button')].map(e => e.textContent)")) == 5
    finally:
        ecran(site, 1440, 900)


# ── Se lire ──────────────────────────────────────────────────────────


def _luminance(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, v, b = (x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c)
    return .2126 * r + .7152 * v + .0722 * b


def test_chaque_couleur_de_texte_se_lit_sur_chaque_fond():
    css = (CLIENT / "src" / "style.css").read_text(encoding="utf-8")
    j = dict(re.findall(r"--([\w-]+): (#[0-9a-f]{6})", css))
    # Les fonds reels : la page, le menu, une carte, un bouton.
    for fond in (j["fond"], j["menu"], j["carte"], j["leve"]):
        for texte in ("encre", "e2", "e3", "vert", "rouge", "ambre", "bleu", "atp", "wta", "dbl"):
            a, b = sorted((_luminance(j[texte]), _luminance(fond)), reverse=True)
            assert (a + .05) / (b + .05) >= 4.5, (texte, fond, round((a + .05) / (b + .05), 2))
