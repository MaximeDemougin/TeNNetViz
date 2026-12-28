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
from datetime import date, timedelta
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "tests"))
pytest.importorskip("websocket", reason="websocket-client absent")
from test_navigateur import CHROME, _Navigateur, _port_libre  # noqa: E402

CLIENT = RACINE / "web" / "client"
pytestmark = pytest.mark.skipif(CHROME is None or not (CLIENT / "dist" / "index.html").exists(),
                                reason="navigateur absent, ou client pas construit")
GEANT = "document.querySelector('.geant .cache')?.textContent"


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
    nav.cdp("Page.navigate", url=nav.adresse)
    attendre(nav, "!!document.querySelector('form, .geant')", "le site")
    nav.js("fetch('/api/deconnexion', {method: 'POST'}).then(() => localStorage.clear())")
    nav.cdp("Page.navigate", url=nav.adresse)
    time.sleep(0.3)
    attendre(nav, "!!document.querySelector('form')", "la connexion")


def dedans(nav):
    nav.cdp("Page.navigate", url=nav.adresse)
    attendre(nav, "!!document.querySelector('form, .geant')", "le site")
    if nav.js("!!document.querySelector('form')"):
        remplir(nav, "#identifiant", "demo")
        remplir(nav, "#passe", "demo")
        nav.js("document.querySelector('form').requestSubmit()")
    attendre(nav, f"!!{GEANT}", "l'accueil")
    nav.js("localStorage.getItem('unites') === '1' && document.querySelector('[role=switch]').click()")
    attendre(nav, f"{GEANT}?.includes('€') && document.querySelector('.courbe').clientWidth > 0", "les euros")
    return nav.js("fetch('/api/accueil').then(r => r.json())")


def ecrit(v):
    n = f"{abs(v):,.0f}".replace(",", "\u00a0")
    return ("−" if v < 0 else "+") + n + "\u00a0€"


def par_jour(r, circuit=None):
    """Le gain de chaque jour, tous circuits ou un seul."""
    jours = {}
    for x in r["journees"]:
        if circuit in (None, x["k"]):
            jours[x["j"]] = jours.get(x["j"], 0) + x["g"]
    return [jours[j] for j in sorted(jours)]


def test_un_refus_se_dit_au_bon_endroit(site):
    dehors(site)
    remplir(site, "#identifiant", "demo")
    remplir(site, "#passe", "faux")
    site.js("document.querySelector('form').requestSubmit()")
    attendre(site, "document.querySelector('[role=alert]').textContent.includes('incorrect')", "le refus")
    assert site.js("document.activeElement.id") == "passe"
    assert site.js("document.querySelector('#passe').getAttribute('aria-invalid')") == "true"


def test_le_total_affiche_est_celui_du_serveur(site):
    r = dedans(site)
    assert site.js(GEANT) == ecrit(r["bilan"]["gain"])


def test_parcourir_la_courbe_puis_en_sortir(site):
    r = dedans(site)
    boite = site.js("(() => { const b = document.querySelector('.courbe').getBoundingClientRect(); return [b.x, b.y, b.width]; })()")
    site.cdp("Input.dispatchMouseEvent", type="mouseMoved", x=boite[0] + boite[2] * .5, y=boite[1] + 120)
    attendre(site, "document.querySelector('.saison dt').textContent === 'Ce jour-là'", "le jour survolé")
    k = int(site.js("document.querySelector('[role=slider]').getAttribute('aria-valuenow')"))
    assert site.js(GEANT) == ecrit(sum(par_jour(r)[:k])), "le cumul de CE jour"
    site.cdp("Input.dispatchMouseEvent", type="mouseMoved", x=5, y=5)
    attendre(site, f"{GEANT} === {json.dumps(ecrit(r['bilan']['gain']))}", "le total revenu")


def test_la_courbe_se_parcourt_au_clavier(site):
    r = dedans(site)
    site.js("document.querySelector('[role=slider]').focus()")
    site.cdp("Input.dispatchKeyEvent", type="keyDown", key="ArrowLeft", code="ArrowLeft", windowsVirtualKeyCode=37)
    attendre(site, f"{GEANT} === {json.dumps(ecrit(sum(par_jour(r)[:-1])))}", "la veille")
    site.cdp("Input.dispatchKeyEvent", type="keyDown", key="Escape", code="Escape", windowsVirtualKeyCode=27)
    attendre(site, f"{GEANT} === {json.dumps(ecrit(r['bilan']['gain']))}", "le total")


@pytest.mark.parametrize("nom,jours", [("90 jours", 90), ("30 jours", 30), ("7 jours", 7)])
def test_une_periode_compte_ses_jours_et_eux_seuls(site, nom, jours):
    r = dedans(site)
    debut = (date.fromisoformat(r["maintenant"][:10]) - timedelta(days=jours - 1)).isoformat()
    attendu = sum(x["g"] for x in r["journees"] if x["j"] >= debut)
    site.js(f"[...document.querySelectorAll('[role=radio]')].find(b => b.textContent === '{nom}').click()")
    attendre(site, f"{GEANT} === {json.dumps(ecrit(attendu))}", f"{nom} : {ecrit(attendu)}")


def test_une_surface_choisie_SURVIT_a_l_actualisation(site):
    r = dedans(site)
    terre = next(s for s in r["surfaces"] if s["s"] == "Terre battue")
    site.js("[...document.querySelectorAll('.ruban button')].find(b => b.textContent === 'terre battue').click()")
    attendre(site, "document.querySelector('.titre').textContent.includes('terre battue')", "la terre battue")
    vu = site.js(GEANT)
    k = r["surfaces"].index(terre)
    fin = r["surfaces"][k + 1]["debut"]
    assert vu == ecrit(sum(x["g"] for x in r["journees"] if terre["debut"] <= x["j"] < fin)), \
        "le premier jour de la surface suivante compte deja pour elle"
    avant = site.js("performance.getEntriesByType('resource').filter(e => e.name.includes('/api/accueil')).length")
    attendre(site, "performance.getEntriesByType('resource').filter(e => e.name.includes('/api/accueil')).length"
                   f" > {avant}", "une actualisation")
    time.sleep(0.4)
    assert site.js(GEANT) == vu, "l'actualisation a perdu le choix"


def test_sans_euros_il_n_en_reste_AUCUN_et_le_choix_dure(site):
    dedans(site)
    site.js("document.querySelector('[role=switch]').click()")
    attendre(site, f"{GEANT}?.endsWith('u')", "les unités")
    reste = "document.body.innerText.replace('Sans euros', '').replace('Sans €', '')"
    assert "€" not in site.js(reste)
    assert "€" not in site.js("[...document.querySelectorAll('[aria-label],[title],[aria-valuetext]')].map("
                              "e => [e.ariaLabel, e.title, e.getAttribute('aria-valuetext')]).join(' ')")
    site.cdp("Page.reload")
    time.sleep(0.4)
    attendre(site, f"{GEANT}?.endsWith('u')", "les unités, encore")
    site.js("localStorage.clear()")


def afficher(nav, nom):
    nav.js(f"[...document.querySelectorAll('[role=radio]')].find(b => b.textContent === '{nom}').click()")
    attendre(nav, f"!!document.querySelector('main.epure') === {'true' if nom == 'Épuré' else 'false'}", f"l'affichage {nom}")


def test_l_affichage_epure_dit_les_MEMES_chiffres_et_se_retient(site):
    r = dedans(site)
    try:
        afficher(site, "Épuré")
        assert site.js(GEANT) == ecrit(r["bilan"]["gain"])
        assert site.js("document.querySelectorAll('.ruban, .ligne, .forme, rect').length") == 0, "rien de l'autre"
        listes = site.js("""[...document.querySelectorAll('.liste')].map(s => [...s.querySelectorAll('li')]
            .map(l => [l.dataset.circuit, l.querySelector('.valeur').textContent]))""")
        assert listes[0] == [[x["circuit"], ecrit(x["possible"])] for x in r["en_jeu"][:6]]
        assert listes[1] == [[x["circuit"], ecrit(x["gain"])] for x in r["resultats"][:6]]
        site.cdp("Page.reload")
        time.sleep(0.4)
        attendre(site, "!!document.querySelector('main.epure')", "l'affichage epure, encore")
    finally:
        afficher(site, "Complet")
        site.js("localStorage.clear()")


@pytest.mark.parametrize("affichage", ["Complet", "Épuré"])
@pytest.mark.parametrize("largeur", [360, 390, 768, 1024, 1440, 1920])
def test_rien_ne_deborde_et_tout_se_touche(site, largeur, affichage):
    try:
        ecran(site, largeur, 860)
        dedans(site)
        afficher(site, affichage)
        time.sleep(0.5)
        assert site.js("document.documentElement.scrollWidth") <= largeur
        if largeur < 600:
            petits = site.js("""[...document.querySelectorAll('button, select, nav a')].filter(b => !b.closest('.ruban'))
                .map(b => [b.innerText.slice(0, 20), b.getBoundingClientRect().height]).filter(x => x[1] && x[1] < 36)""")
            assert petits == []
    finally:
        afficher(site, "Complet")
        site.js("localStorage.clear()")
        ecran(site, 1440, 900)


def _luminance(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, v, b = (x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c)
    return .2126 * r + .7152 * v + .0722 * b


def _contraste(a, b):
    x, y = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (x + .05) / (y + .05)


def test_tout_texte_se_lit_le_jour_et_la_nuit():
    css = (CLIENT / "src" / "style.css").read_text(encoding="utf-8")
    nuit = dict(re.findall(r"--([\w-]+): (#[0-9a-f]{6})", css.split("@media (prefers-color-scheme")[0]))
    jours = [dict(re.findall(r"--([\w-]+): (#[0-9a-f]{3,6})", b.split("}")[0])) for b in css.split("color-scheme: light;")[1:]]
    assert len(jours) == 2 and jours[0] == jours[1], \
        "le theme clair est ecrit deux fois : les deux doivent etre identiques"
    for nom, j in (("nuit", nuit), ("jour", {**nuit, **jours[1]})):
        j = {k: v if len(v) == 7 else "#" + "".join(c * 2 for c in v[1:]) for k, v in j.items()}
        for texte in ("encre", "encre2", "encre3", "vert", "perte", "atp", "wta", "doubles"):
            for fond in ("fond", "plan"):
                assert _contraste(j[texte], j[fond]) >= 4.5, (nom, texte, fond)
        assert _contraste(j["sur-bouton"], j["bouton"]) >= 4.5
        # Le fond est NEUTRE : du vert sur du vert, et plus rien ne ressort.
        for fond in ("fond", "plan", "creux", "trait"):
            canaux = [int(j[fond][k:k + 2], 16) for k in (1, 3, 5)]
            assert max(canaux) - min(canaux) <= 14, (nom, fond, "a une couleur")


@pytest.mark.parametrize("rang,circuit", [(0, "ATP"), (1, "WTA"), (2, "Doubles")])
def test_choisir_un_circuit_filtre_TOUTE_la_page_et_se_defait(site, rang, circuit):
    r = dedans(site)
    tuile = f"document.querySelectorAll('.tuiles button')[{rang}]"
    assert ecrit(sum(par_jour(r, circuit))) in site.js(f"{tuile}.textContent"), "la tuile dit SON gain"
    site.js(f"{tuile}.click()")
    attendre(site, f"{GEANT} === {json.dumps(ecrit(sum(par_jour(r, circuit))))}", f"le total {circuit}")
    site.js("document.querySelector('.suite')?.click()")
    time.sleep(0.2)
    vus = site.js("[...document.querySelectorAll('.ligne, .occasions li[data-circuit], li[data-circuit]')].map(e => e.dataset.circuit)")
    assert vus and set(vus) == {circuit}
    attendus = sum(x["circuit"] == circuit for x in r["en_jeu"])
    assert site.js("document.querySelectorAll('.ligne').length") == attendus
    site.js(f"{tuile}.click()")
    attendre(site, f"{GEANT} === {json.dumps(ecrit(r['bilan']['gain']))}", "tous les circuits, de nouveau")


def test_le_logo_n_apparait_qu_UNE_fois_par_page(site):
    dedans(site)
    assert site.js("document.querySelectorAll('[data-logo]').length") == 1
    dehors(site)
    assert site.js("document.querySelectorAll('[data-logo]').length") == 1


def test_rien_n_est_epais():
    """Graisse 500 au plus, trait de 2 px au plus : quand tout est gras, rien ne ressort."""
    for f in [*(CLIENT / "src").rglob("*.svelte"), CLIENT / "src" / "style.css"]:
        if f.name == "Marque.svelte":
            continue  # le logo a ses propres traits, a sa propre echelle
        css = re.sub(r"@font-face \{.*?\}", "", f.read_text(encoding="utf-8"), flags=re.S)
        graisses = [int(g) for g in re.findall(r"(?:font-weight: |font: )(\d{3})\b", css)]
        traits = [float(t) for t in re.findall(r"stroke-width[:=]\"? ?([\d.]+)", css)]
        bords = [float(t) for t in re.findall(r"border(?:-(?:top|right|bottom|left|width))?: ([\d.]+)px", css)]
        assert max(graisses, default=0) <= 500 and max(traits + bords, default=0) <= 2, f.name


def test_le_vert_ne_sert_qu_a_l_argent_gagne():
    """Une couleur qui sert a tout ne dit plus rien."""
    permis = ("gain", "bout", ".courbe", ".haut i", ".ecart", ".possible")
    for f in (CLIENT / "src").rglob("*.svelte"):
        for selecteur in re.findall(r"([^{}\n;]*)\{[^{}]*var\(--vert\)[^{}]*\}", f.read_text(encoding="utf-8")):
            assert any(p in selecteur for p in permis), f"{f.name} : {selecteur.strip()}"


def test_les_paris_en_cours_disent_risque_et_gain_a_la_meme_echelle(site):
    r = dedans(site)
    large = site.js("""[...document.querySelectorAll('.ligne')].map(l => [l.querySelector('.risque'), l.querySelector('.piste .gain')]
        .map(e => e.getBoundingClientRect().width))""")
    p = r["en_jeu"][:len(large)]
    unite = large[0][0] / p[0]["mise"]
    for (risque, gain), x in zip(large, p):
        assert risque == pytest.approx(x["mise"] * unite, abs=1) and gain == pytest.approx(x["possible"] * unite, abs=1)
    avant = len(large)
    site.js("document.querySelector('.suite').click()")
    attendre(site, f"document.querySelectorAll('.ligne').length === {len(r['en_jeu'])}", f"les {len(r['en_jeu'])} paris")
    assert len(r["en_jeu"]) > avant
