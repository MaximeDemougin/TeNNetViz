"""LA feuille de style. Injectee une fois par passage, depuis `app.py`.

Les accroches sont les classes que Streamlit derive des cles (`st-key-…`) et
ses `data-testid`, jamais ses classes generees : celles-ci changent a chaque
version, et le site en ligne ne tourne pas forcement sur celle du verrou.

Tout ce que le site dessine lui-meme porte le prefixe `tn-`.

Le parti pris : un court, pas un tableau de bord. Des aplats, des lignes
blanches, des angles droits. Une section s'ouvre par une LIGNE, comme un fond
de court ; il n'y a ni carte arrondie, ni ombre, ni degrade, ni lueur. La seule
chose ronde est la balle.
"""

from __future__ import annotations

from apparence.jetons import CLAIR, SOMBRE, transparent


#: Les voiles : une teinte de sens, tres diluee, pour un fond.
_VOILES = {"gain-voile": ("gain", .13), "perte-voile": ("perte", .13),
           "alerte-voile": ("alerte", .15), "accent-voile": ("accent", .14),
           "back-voile": ("back", .12), "lay-voile": ("lay", .12),
           "atp-voile": ("atp", .12), "wta-voile": ("wta", .12)}


def _variables() -> str:
    """Les deux jeux de couleurs dans UNE feuille, le navigateur choisit.

    Changer de theme dans le menu ne relance pas la page : une feuille ecrite
    pour un seul theme restait sombre sur un fond devenu clair. `light-dark()`
    suit la propriete `color-scheme`, que Streamlit pose lui-meme sur
    l'application. Un navigateur trop ancien garde le jeu sombre.
    """
    def _valeurs(j):
        return {**{c.replace("_", "-"): v for c, v in j.items() if c != "nom"},
                **{n: transparent(j[c], o) for n, (c, o) in _VOILES.items()}}

    sombre, clair = _valeurs(SOMBRE), _valeurs(CLAIR)
    simple = "".join(f"--{c}:{v};" for c, v in sombre.items())
    double = "".join(f"--{c}:light-dark({clair[c]},{v});" for c, v in sombre.items())
    return (f":root {{ {simple} }}\n@supports (color:light-dark(#fff,#000)) "
            f"{{ :root {{ {double} }} }}")


def feuille(theme: str = "dark") -> str:
    """`theme` ne sert qu'aux FENETRES et aux menus : Streamlit les accroche a
    la page, hors de l'application, ou rien ne pose `color-scheme`. En ouvrir
    un relance la page, donc cette valeur-la est toujours a jour pour eux."""
    return f"""<style>
{_variables()}
:root {{ --affiche:Anybody, "Special Gothic", system-ui, sans-serif; }}
:root {{ color-scheme:{'light' if theme == 'light' else 'dark'}; }}

/* ── Le cadre de la page ─────────────────────────────────────────── */
/* L'entete de Streamlit est POSEE sur notre barre, transparente et sur toute
   la largeur : sans cette regle, elle prend tous les clics du menu. Seuls ses
   propres boutons doivent encore repondre. */
[data-testid="stHeader"] {{ background:transparent; height:3.6rem; }}
[data-testid="stHeader"], [data-testid="stHeader"] * {{ pointer-events:none; }}
[data-testid="stHeader"] button, [data-testid="stHeader"] button *,
[data-testid="stMainMenu"], [data-testid="stMainMenu"] * {{ pointer-events:auto; }}
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
[data-testid="stExpandSidebarButton"] {{ display:none; }}
[data-testid="stMainBlockContainer"] {{ padding:0 1.75rem 4rem; max-width:1640px; }}
h1, h2, h3, h4 {{ font-family:var(--affiche) !important; }}
h1 {{ font-variation-settings:"wdth" 118; letter-spacing:-.02em; line-height:1 !important;
  padding:.5rem 0 .6rem !important; text-wrap:balance; }}
h2, h3, h4 {{ font-variation-settings:"wdth" 100; font-weight:850 !important; }}
[data-testid="stMain"] :is(h2,h3,h4) {{ padding:.5rem 0 .3rem !important; }}
[data-testid="stHeadingWithActionElements"] a, [data-testid="stHeaderActionElements"] {{ display:none !important; }}
a:focus-visible, button:focus-visible {{ outline:3px solid var(--accent); outline-offset:2px; }}
[data-testid="stMetricValue"] {{ font-family:var(--affiche); font-size:1.6rem; font-weight:800; }}

/* ── La barre du haut ────────────────────────────────────────────── */
[data-testid="stLayoutWrapper"]:has(> .st-key-barre) {{ position:sticky; top:0; z-index:90; }}
.st-key-barre {{ background:var(--fond); border-bottom:3px solid var(--ligne);
  margin:0 -1.75rem 1rem; padding:0 4.2rem 0 1.75rem; min-height:3.6rem;
  width:calc(100% + 3.5rem) !important; max-width:none !important; flex-wrap:nowrap !important; gap:.2rem !important; }}
.st-key-barre [data-testid="stPageLink-NavLink"] {{ background:none !important;
  padding:1.05rem .8rem .8rem; border-bottom:5px solid transparent; margin-bottom:-3px; }}
.st-key-barre [data-testid="stPageLink-NavLink"] p {{ color:var(--encre2); font-weight:500;
  font-size:1rem; white-space:nowrap; }}
.st-key-barre [data-testid="stPageLink-NavLink"]:hover p {{ color:var(--encre); }}
.st-key-barre [class*="st-key-nav_actif"] [data-testid="stPageLink-NavLink"] {{
  border-bottom-color:var(--accent); }}
.st-key-barre [class*="st-key-nav_actif"] [data-testid="stPageLink-NavLink"] p {{
  color:var(--encre); font-weight:700; }}
[data-testid="stLayoutWrapper"]:has(> .st-key-barre_reglages) {{ margin-left:auto; }}
.st-key-barre_reglages > [data-testid="stElementContainer"]:has(.tn-etat),
.st-key-barre_reglages [data-testid="stHtml"] {{ width:auto !important; flex:none; }}
.st-key-barre_reglages {{ flex:none !important; width:auto !important;
  flex-wrap:nowrap !important; align-items:center; }}
.st-key-barre_reglages button {{ white-space:nowrap; }}
.st-key-barre > [data-testid="stElementContainer"]:first-child {{ flex:none; width:auto !important; }}
.st-key-barre > :first-child, .st-key-barre > :first-child > * {{ width:auto !important; flex:none; }}
.st-key-choix_saison {{ width:10.6rem !important; }}
.tn-marque {{ display:flex; align-items:center; gap:.55rem; margin-right:1.2rem; font-family:var(--affiche);
  font-variation-settings:"wdth" 125; font-weight:900; font-size:1.2rem; color:var(--encre); white-space:nowrap; }}
/* Le logo, en une couleur : la forme sert de pochoir. */
.tn-balle {{ display:inline-block; width:2.1rem; height:2.1rem; background:var(--accent);
  -webkit-mask:url(app/static/balle.png) center/contain no-repeat;
  mask:url(app/static/balle.png) center/contain no-repeat; }}
.tn-etat {{ display:inline-block; font-size:.87rem; font-weight:600; padding:.2rem .6rem;
  white-space:nowrap; background:var(--balle); color:#0C1C40; }}

/* ── Les choix ───────────────────────────────────────────────────── */
/* La vue d'une page : le seul choix en couleur pleine. Les autres (periode,
   axe, circuit) se soulignent. */
[data-testid="stButtonGroup"] button {{ border:0 !important; border-radius:0 !important; font-weight:500;
  background:var(--carte) !important; box-shadow:none !important; margin:0 !important; }}
[data-testid="stButtonGroup"] button p {{ color:var(--encre2) !important; }}
[data-testid="stButtonGroup"] button:hover p {{ color:var(--encre) !important; }}
[data-testid="stButtonGroup"] button[data-testid$="Active"],
[data-testid="stButtonGroup"] button[data-selected="true"] {{ background:var(--creux) !important;
  box-shadow:inset 0 -3px 0 var(--encre) !important; }}
[data-testid="stButtonGroup"] button[data-testid$="Active"] p,
[data-testid="stButtonGroup"] button[data-selected="true"] p {{  /* depuis Streamlit 1.6x */
  color:var(--encre) !important; font-weight:700; }}
[class*="st-key-pref_vue_"] [data-testid="stButtonGroup"] button {{ min-height:2.6rem; padding:0 1.05rem;
  background:none !important; }}
[class*="st-key-pref_vue_"] [data-testid="stButtonGroup"] button p {{ font-size:1rem; }}
[class*="st-key-pref_vue_"] [data-testid="stButtonGroup"] button[data-testid$="Active"],
[class*="st-key-pref_vue_"] [data-testid="stButtonGroup"] button[data-selected="true"] {{
  background:var(--accent) !important; box-shadow:none !important; }}
[class*="st-key-pref_vue_"] [data-testid="stButtonGroup"] button[data-testid$="Active"] p,
[class*="st-key-pref_vue_"] [data-testid="stButtonGroup"] button[data-selected="true"] p {{
  color:var(--sur-accent) !important; }}
.st-key-sous_nav [data-testid="stPageLink-NavLink"] {{ background:none; padding:.45rem 1.05rem; min-height:2.6rem; }}
.st-key-sous_nav [data-testid="stPageLink-NavLink"] * {{ overflow:visible; text-overflow:clip; }}
.st-key-sous_nav [data-testid="stPageLink-NavLink"] p {{ color:var(--encre2); }}
.st-key-sous_nav [class*="nav_actif"] [data-testid="stPageLink-NavLink"] {{ background:var(--accent); }}
.st-key-sous_nav [class*="nav_actif"] [data-testid="stPageLink-NavLink"] p {{ color:var(--sur-accent); font-weight:700; }}
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"] {{
  background:var(--accent) !important; border:0 !important; color:var(--sur-accent) !important; }}
[data-testid="stBaseButton-primary"] p, [data-testid="stBaseButton-primaryFormSubmit"] p {{ font-weight:700; }}
[data-testid="stBaseButton-primary"]:hover, [data-testid="stBaseButton-primaryFormSubmit"]:hover {{
  background:var(--encre) !important; color:var(--fond) !important; }}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] * {{ opacity:1; color:var(--encre2) !important; }}
[data-testid="stSliderThumbValue"], [data-testid="stSliderThumbValue"] * {{ color:var(--encre) !important; }}

/* ── Les textes ──────────────────────────────────────────────────── */
.tn-tete p {{ margin:0; color:var(--encre2); font-size:1rem; }}
.tn-duo {{ font-family:var(--affiche); font-weight:850; font-size:1.7rem; line-height:1.2; }}
.tn-duo .contre {{ color:var(--encre2); font-weight:500; font-size:.7em; }}
.tn-note {{ color:var(--encre2); font-size:.9rem; line-height:1.45; max-width:72ch; margin:0; }}
.tn-titre {{ display:flex; justify-content:space-between; align-items:baseline; gap:1rem; margin:0; }}
.tn-titre b {{ font-family:var(--affiche); font-variation-settings:"wdth" 104; font-weight:850; font-size:1.22rem; }}
.tn-titre span {{ color:var(--encre2); font-size:.93rem; text-align:right; }}
.gain {{ color:var(--gain-texte) !important; }}
.perte {{ color:var(--perte-texte) !important; }}
.muet {{ color:var(--encre3) !important; }}
.tn-vide {{ padding:1rem 0; color:var(--encre2); font-size:1rem; line-height:1.5; }}
.tn-vide b {{ display:block; color:var(--encre); font-family:var(--affiche); font-weight:850; font-size:1.22rem; }}
.tn-lecture {{ color:var(--encre2); font-size:1rem; line-height:1.45; max-width:80ch; }}
.tn-lecture b {{ color:var(--encre); font-weight:700; }}
.tn-etiquette {{ display:inline-block; font-size:.87rem; font-weight:600; padding:.1rem .5rem;
  background:var(--creux); color:var(--encre2); white-space:nowrap; }}

/* ── Une section : elle s'ouvre par une ligne ────────────────────── */
[class*="st-key-carte_"] {{ border-top:3px solid var(--ligne); padding:.8rem 0 1rem; gap:.75rem !important; }}
[class*="st-key-carte_"] [class*="st-key-carte_"] {{ border-top:0; padding:0; }}
div[class*="st-key-carte-"] {{ background:none; border:0; border-top:3px solid var(--ligne); padding-inline:0; }}

/* ── Les chiffres : un tableau d'affichage ───────────────────────── */
.tn-mesures {{ display:grid; grid-auto-flow:column; grid-auto-columns:minmax(0,auto); justify-content:start;
  column-gap:clamp(1.6rem,4.5vw,4.4rem); padding:.3rem 0 .6rem; }}
.tn-mesure {{ min-width:0; }}
.tn-mesure > span {{ display:block; color:var(--encre2); font-size:.95rem; white-space:nowrap; }}
.tn-mesure strong {{ display:block; font-family:var(--affiche); font-variation-settings:"wdth" 96;
  font-weight:850; font-size:2.35rem; line-height:1.12; letter-spacing:.01em; white-space:nowrap; }}
.tn-mesure small {{ display:block; color:var(--encre2); font-size:.9rem; line-height:1.35; }}

/* ── Le terrain : la saison, peinte sur ses surfaces ─────────────── */
.st-key-terrain {{ position:relative; }}
.st-key-g_accueil, .st-key-g_courbe {{ background:var(--terrain-neutre); }}
[data-testid="stLayoutWrapper"]:has(> .st-key-terrain) + * {{ margin-top:.6rem; }}
.st-key-terrain .tn-affiche {{ color:#fff; }}
.st-key-terrain [data-testid="stElementContainer"]:has(.tn-affiche) {{ position:absolute; z-index:3; left:0; right:0; top:0;
  pointer-events:none; }}
.tn-affiche {{ display:flex; justify-content:space-between; align-items:flex-start; gap:1.5rem; padding:1.3rem 1.7rem; }}
.tn-affiche .geant {{ font-family:var(--affiche); font-weight:900; font-variation-settings:"wdth" 112;
  font-size:clamp(3.6rem,10.6vw,10.4rem); line-height:.86; letter-spacing:-.02em; white-space:nowrap; }}
.tn-affiche .dessous {{ display:block; font-size:1.12rem; font-weight:500; margin-top:.35rem; }}
.tn-affiche dl {{ display:flex; gap:clamp(1.2rem,2.6vw,2.6rem); margin:0; text-align:right; }}
.tn-affiche dt {{ font-size:1rem; font-weight:500; white-space:nowrap; }}
.tn-affiche dd {{ margin:0; padding:0; font-family:var(--affiche); font-weight:850; font-size:1.75rem; line-height:1.15;
  font-variation-settings:"wdth" 92; letter-spacing:.02em; white-space:nowrap; }}
.tn-affiche dl, .tn-affiche dd {{ padding-inline:0 !important; margin-inline:0 !important; }}

/* Le chiffre de tete roule comme un tableau de score, une fois, a l'arrivee.
   Chaque case porte son chiffre cache pour en garder la largeur exacte. */
.tn-rouleau {{ user-select:none; }}
.tn-rouleau .case {{ display:inline-block; position:relative; overflow:hidden; height:1em; vertical-align:top; }}
.tn-rouleau .fixe {{ display:inline-block; height:1em; vertical-align:top; white-space:pre; }}
.tn-rouleau .case > b {{ visibility:hidden; font-weight:inherit; }}
.tn-rouleau .bande {{ position:absolute; left:0; right:0; top:0; text-align:center;
  transform:translateY(calc(var(--d) * -10%));
  animation:tn-rouler 1.1s cubic-bezier(.16,.9,.25,1) backwards; animation-delay:calc(var(--n) * 70ms); }}
.tn-rouleau .bande em {{ display:block; height:1em; font-style:normal; }}
.tn-affiche .geant, .tn-rouleau .case, .tn-rouleau .bande em, .tn-rouleau .fixe {{ line-height:1; }}
@keyframes tn-rouler {{ from {{ transform:translateY(0); }} }}
.tn-lu {{ position:absolute; width:1px; height:1px; overflow:hidden; clip-path:inset(50%); white-space:nowrap; }}
.st-key-g_accueil .scatterlayer, .st-key-g_courbe .scatterlayer, .st-key-g_un_joueur .scatterlayer {{
  animation:tn-reveler 1.4s cubic-bezier(.35,0,.15,1) backwards; }}
@keyframes tn-reveler {{ from {{ clip-path:inset(-12% 100% -12% 0); }} to {{ clip-path:inset(-12% -4% -12% 0); }} }}

/* ── Les matchs : un tableau de score ────────────────────────────── */
.tn-score {{ display:grid; gap:2px; min-width:0; }}
.tn-score .rang {{ display:flex; align-items:center; gap:.1rem; min-width:0; line-height:1.3; }}
.tn-score .qui {{ flex:1; min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; color:var(--encre2); }}
.tn-score .rang i {{ font-style:normal; font-family:var(--affiche); font-weight:500; width:1.35rem; text-align:center;
  font-size:.98rem; color:var(--encre3); flex:none; }}
.tn-score .rang i.set {{ color:var(--encre); font-weight:900; }}
.tn-score .choisi .qui {{ color:var(--encre); font-weight:700; }}
/* La balle : notre joueur. */
.tn-score .choisi .qui::before, .tn-paris .choisi::before, .balle {{ content:""; display:inline-block; width:.62rem; height:.62rem;
  border-radius:50%; background:var(--balle); margin-right:.5rem; vertical-align:.02em; box-shadow:0 0 0 1.5px var(--pourtour); }}
:root {{ --pourtour:light-dark(#0C1C40,transparent); }}

/* ── Les listes : une ligne, un match ────────────────────────────── */
.tn-liste {{ display:grid; font-size:1rem; }}
.tn-liste > div, .tn-liste > a {{ display:grid; align-items:center; column-gap:1rem;
  padding:.6rem 0; border-top:1px solid var(--trait); color:inherit; text-decoration:none; min-width:0; }}
.tn-liste > :first-child {{ border-top:0; }}
.tn-liste > a:hover {{ background:var(--carte); box-shadow:-.7rem 0 0 var(--carte), .7rem 0 0 var(--carte); }}
.tn-liste .groupe {{ display:block; font-weight:700; padding:.8rem 0 .35rem; border-top:0; }}
.tn-liste .groupe + a {{ border-top:0; }}
.tn-liste .deux {{ min-width:0; }}
.tn-liste .deux b, .tn-liste .deux i {{ display:block; font-style:normal; font-weight:600;
  white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
/* Un nom de joueur se lit en entier : deux lignes plutot que trois points. */
.tn-liste .deux b {{ white-space:normal; display:-webkit-box; -webkit-box-orient:vertical;
  -webkit-line-clamp:2; line-height:1.35; }}
.tn-liste .deux i {{ color:var(--encre2); font-size:.93rem; font-weight:400; }}
.tn-liste .deux b em {{ font-style:normal; font-weight:400; color:var(--encre2); }}
.tn-liste .chiffre {{ text-align:right; font-variant-numeric:tabular-nums; white-space:nowrap; }}
.tn-liste .chiffre i {{ display:block; font-style:normal; color:var(--encre2); font-size:.93rem; }}
.tn-liste .fort {{ font-family:var(--affiche); font-variation-settings:"wdth" 92; font-weight:850; font-size:1.3rem;
  line-height:1.2; letter-spacing:.025em; text-align:right; white-space:nowrap; }}
.tn-liste .heure {{ font-family:var(--affiche); font-variation-settings:"wdth" 80; font-weight:700; font-size:1.12rem; }}
.tn-paris > * {{ grid-template-columns:3.4rem minmax(0,1fr) auto auto; }}
.tn-resultats > * {{ grid-template-columns:minmax(0,1fr) 5.4rem; }}
.tn-occasions > * {{ grid-template-columns:minmax(0,1fr) 9.5rem; }}
.tn-terrain-vide {{ height:380px; background:var(--terrain-dur); }}
.st-key-tete_accueil {{ justify-content:space-between; }}
.tn-points > * {{ grid-template-columns:.8rem minmax(0,1fr); align-items:start; }}
.tn-points u {{ width:.8rem; height:.8rem; margin-top:.32rem; text-decoration:none; background:var(--gain); }}
.tn-points u.surveiller {{ background:var(--alerte); }}
.tn-points u.agir {{ background:var(--perte); }}
.tn-points b {{ font-weight:700; }}
.tn-points p {{ margin:0; color:var(--encre2); font-size:.95rem; line-height:1.4; }}
/* Le bandeau d'alerte de l'accueil : une ligne, seulement s'il y a lieu. */
.tn-alerte {{ display:flex; gap:.7rem; align-items:center; padding:.6rem .9rem; font-size:1rem;
  background:var(--carte); border-left:.55rem solid var(--alerte); }}
.tn-alerte.agir {{ border-left-color:var(--perte); }}

/* ── La forme : un trait par pari, au-dessus s'il a gagne ────────── */
.tn-forme {{ display:grid; grid-auto-flow:column; grid-auto-columns:minmax(0,1fr); gap:3px; height:5.4rem; }}
.tn-forme span {{ position:relative; }}
.tn-forme u {{ position:absolute; left:0; right:0; text-decoration:none; }}
.tn-forme .haut u {{ bottom:50%; background:var(--gain); }}
.tn-forme .sous u {{ top:50%; background:var(--perte); }}
.tn-forme span::after {{ content:""; position:absolute; left:-3px; right:0; top:50%; height:1px; background:var(--encre3); }}

/* ── Un avantage : la longueur d'un coup ─────────────────────────── */
.tn-avantage {{ display:flex; align-items:center; gap:.7rem; }}
.tn-avantage .piste {{ flex:1; height:.5rem; background:var(--creux); }}
.tn-avantage .piste u {{ display:block; height:100%; background:var(--gain); text-decoration:none; }}
.tn-avantage .piste u.sous {{ background:var(--perte); }}
.tn-avantage b {{ font-weight:700; font-variant-numeric:tabular-nums; white-space:nowrap; }}

/* ── La fiche d'un pari ──────────────────────────────────────────── */
[class*="st-key-carte_pari_"], [class*="st-key-carte_avenir_"], [class*="st-key-carte_ws_"] {{
  border-top:0; background:var(--carte); padding:.85rem 1rem .8rem; gap:.55rem !important; }}
.tn-fiche {{ display:grid; gap:.6rem; }}
.tn-fiche .ligne {{ display:flex; justify-content:space-between; gap:.8rem;
  color:var(--encre2); font-size:.93rem; min-width:0; }}
.tn-fiche .ligne span {{ overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }}
.tn-fiche .ligne a {{ display:inline-block; padding:.4rem .3rem; margin:-.4rem 0; }}
.tn-fiche .ligne .heure {{ font-family:var(--affiche); font-variation-settings:"wdth" 80; font-weight:800; color:var(--encre);
  font-size:1.1rem; flex:none; }}
.tn-fiche .camps {{ display:grid; margin:0 -1rem; }}
.tn-fiche .camps div {{ display:flex; align-items:center; justify-content:space-between; gap:.7rem; color:var(--encre2);
  font-size:1.12rem; min-width:0; padding:.4rem 1rem; }}
.tn-fiche .camps div span {{ overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }}
.tn-fiche .camps .choisi {{ background:var(--balle); color:#0C1C40; font-weight:700; }}
.tn-fiche .camps .choisi b {{ font-family:var(--affiche); font-weight:900; font-size:1.55rem; line-height:1; }}
.tn-fiche .somme {{ display:flex; gap:1.6rem; font-size:.93rem; color:var(--encre2); }}
.tn-fiche .somme b {{ color:var(--encre); font-size:1.05rem; font-weight:700; font-variant-numeric:tabular-nums; margin-left:.3rem; }}

/* Un bouton-texte dans un bloc : une ligne, pas un pave. */
[class*="st-key-carte_"] [data-testid="stBaseButton-tertiary"],
[class*="st-key-carte_"] [data-testid="stBaseLinkButton-tertiary"] {{ min-height:1.9rem; padding:0; color:var(--encre2); }}
[class*="st-key-carte_"] [data-testid="stBaseButton-tertiary"] p,
[class*="st-key-carte_"] [data-testid="stBaseLinkButton-tertiary"] p {{ font-size:.95rem; font-weight:600;
  text-decoration:underline; text-decoration-thickness:2px; text-underline-offset:.25em; }}
[class*="st-key-carte_"] [data-testid="stBaseButton-tertiary"]:hover p {{ color:var(--encre); }}

/* ── Le face-a-face d'un match a venir ───────────────────────────── */
.tn-duel {{ display:grid; margin:0 -1rem; }}
.tn-duel .rang {{ display:grid; grid-template-columns:minmax(0,1fr) 3.1rem 3.1rem 4.4rem;
  align-items:baseline; column-gap:.5rem; padding:.38rem 1rem; font-variant-numeric:tabular-nums; }}
.tn-duel .rang > * {{ text-align:right; white-space:nowrap; }}
.tn-duel .rang > :first-child {{ text-align:left; overflow:hidden; text-overflow:ellipsis; font-size:1.08rem; }}
.tn-duel .rang.tete {{ color:var(--encre2); font-size:.9rem; padding-bottom:0; }}
.tn-duel .rang.occasion {{ background:var(--balle); color:#0C1C40; font-weight:700; }}
.tn-duel .rang.occasion .gain, .tn-duel .rang.occasion .perte, .tn-duel .rang.occasion .muet {{ color:#0C1C40 !important; }}

/* ── Le carnet d'un marche ───────────────────────────────────────── */
.tn-carnet {{ display:grid; gap:.35rem; font-variant-numeric:tabular-nums; }}
.tn-carnet .rang {{ display:grid; grid-template-columns:minmax(0,1.5fr) repeat(6,minmax(0,1fr)) 4.1rem;
  gap:2px; align-items:stretch; }}
.tn-carnet .rang > b {{ font-weight:700; align-self:center; overflow:hidden; font-size:1rem;
  line-height:1.2; padding-right:.4rem; display:-webkit-box; -webkit-box-orient:vertical;
  -webkit-line-clamp:2; overflow-wrap:anywhere; }}
.tn-carnet .rang.tete {{ color:var(--encre2); font-size:.9rem; text-align:center; }}
.tn-carnet .prix {{ text-align:center; padding:.3rem .1rem; background:var(--creux); font-weight:700; font-size:.97rem;
  line-height:1.15; }}
.tn-carnet .prix i {{ display:block; font-style:normal; font-weight:400; font-size:.87rem; color:var(--encre2); }}
.tn-carnet .prix.back {{ box-shadow:inset 0 -3px 0 var(--back); }}
.tn-carnet .prix.lay {{ box-shadow:inset 0 -3px 0 var(--lay); }}
.tn-carnet .ev {{ align-self:center; text-align:right; font-weight:700; font-size:.97rem; }}

/* La liste defile : ce qui depasse s'estompe au lieu d'etre tranche net, et
   redevient net en bas de course. Sans rien a faire defiler, aucun effet. */
@keyframes tn-fondu {{
  0%, 88% {{ -webkit-mask-size:100% calc(100% - 3.2rem), 100% 3.2rem; mask-size:100% calc(100% - 3.2rem), 100% 3.2rem; }}
  100% {{ -webkit-mask-size:100% 100%, 100% 0; mask-size:100% 100%, 100% 0; }} }}
@supports (animation-timeline:scroll()) {{ .st-key-defile_en_jeu {{
  -webkit-mask:linear-gradient(#000,#000) top/100% 100% no-repeat, linear-gradient(#000,transparent) bottom/100% 0 no-repeat;
  mask:linear-gradient(#000,#000) top/100% 100% no-repeat, linear-gradient(#000,transparent) bottom/100% 0 no-repeat;
  animation:tn-fondu linear both; animation-timeline:scroll(self); }} }}

/* ── Les graphiques ──────────────────────────────────────────────── */
/* L'encre des graphiques suit le theme sans attendre un nouveau calcul. */
.js-plotly-plot .gridlayer path {{ stroke:var(--grille) !important; }}
.js-plotly-plot .zerolinelayer path {{ stroke:var(--neutre) !important; }}
.js-plotly-plot .xtick text, .js-plotly-plot .ytick text, .js-plotly-plot .legendtext,
.js-plotly-plot .xtitle, .js-plotly-plot .ytitle {{ fill:var(--encre2) !important; }}
.js-plotly-plot .annotation-text {{ fill:var(--encre) !important; }}
/* Sur un terrain, tout s'ecrit en blanc : l'aplat ne change pas de theme. */
:is(.st-key-g_accueil,.st-key-g_courbe) .js-plotly-plot .gridlayer path {{ stroke:rgba(255,255,255,.22) !important; }}
:is(.st-key-g_accueil,.st-key-g_courbe) .js-plotly-plot .zerolinelayer path {{ stroke:rgba(255,255,255,.75) !important; }}
:is(.st-key-g_accueil,.st-key-g_courbe) .js-plotly-plot :is(.xtick,.ytick) text,
:is(.st-key-g_accueil,.st-key-g_courbe) .js-plotly-plot :is(.annotation-text,.legendtext,.xtitle) {{ fill:#fff !important; }}
[data-testid="stExpander"] details {{ border-color:var(--trait); background:none; }}

/* Un message qui informe ne crie pas ; une erreur garde sa couleur. */
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]) {{
  background:var(--carte); color:var(--encre2); }}
[data-testid="stAlertContentInfo"] {{ color:var(--encre2); }}
[role="dialog"] {{ background:var(--fond) !important; border:3px solid var(--ligne) !important; box-shadow:none !important; }}

/* ── La connexion ────────────────────────────────────────────────── */
.st-key-scene {{ position:fixed !important; inset:0; z-index:0; pointer-events:none; }}
.st-key-scene iframe {{ position:fixed; inset:0; width:100vw !important; height:100vh !important; }}
.st-key-connexion {{ position:relative; z-index:1; margin-top:13vh; padding:1.9rem 1.9rem 1.7rem;
  background:#0C1C40; border:3px solid #fff; color-scheme:dark; }}
.st-key-connexion label p {{ color:#F4F7FF !important; font-weight:600; }}
.tn-enseigne {{ display:flex; align-items:center; gap:.9rem; color:#fff; font-family:var(--affiche); font-size:2.7rem;
  font-weight:900; letter-spacing:-.02em; font-variation-settings:"wdth" 122; }}
.tn-enseigne .tn-balle {{ width:3.6rem; height:3.6rem; background:#DDF247; }}

/* Un telephone n'a pas la place d'un tableau d'affichage large. */
/* ── Etroit ──────────────────────────────────────────────────────── */
@media (max-width:1180px) {{
  .tn-mesure strong {{ font-size:1.8rem; }}
  .st-key-barre [data-testid="stPageLink-NavLink"] {{ padding-left:.5rem; padding-right:.5rem; }}
  .tn-marque {{ margin-right:.4rem; }}
  .tn-marque span:last-child {{ display:none; }}
}}
@media (max-width:820px) {{
  /* 16 px : la taille ou l'on lit sans approcher le telephone, et sous
     laquelle iOS agrandit la page des qu'on touche un champ. */
  html {{ font-size:16px !important; }}
  /* Un doigt, pas un pointeur. */
  [data-testid="stSegmentedControl"] button, [data-testid="stButtonGroup"] button,
  [class*="st-key-pref_vue_"] [data-testid="stButtonGroup"] button,
  .st-key-sous_nav [data-testid="stPageLink-NavLink"],
  [data-testid="stMain"] [data-testid="stButton"] button,
  [data-testid="stPopover"] button,
  [class*="st-key-carte_"] [data-testid="stBaseButton-tertiary"],
  [class*="st-key-carte_"] [data-testid="stBaseLinkButton-tertiary"] {{ min-height:2.75rem; }}
  [data-testid="stMainBlockContainer"] {{ padding:0 1rem 4rem; }}
  h1 {{ font-size:2rem !important; }}
  /* Deux rangees : la marque et les reglages, puis le menu. */
  .st-key-barre {{ margin:0 -1rem .7rem; padding:.3rem 1rem 0; width:calc(100% + 2rem) !important;
    flex-wrap:wrap !important; row-gap:0 !important; }}
  .tn-marque {{ margin:0; }}
  [data-testid="stLayoutWrapper"]:has(> .st-key-barre_nav) {{ order:3; width:100%; flex:none; }}
  .st-key-barre_nav {{ overflow-x:auto; flex-wrap:nowrap !important; scrollbar-width:none;
    width:100% !important; justify-content:space-between; gap:0 !important; }}
  .st-key-barre_reglages {{ padding-right:2.2rem; gap:.35rem !important; }}
  /* Reste l'icone : ni le mot, ni le chevron. */
  .st-key-barre_reglages [data-testid="stPopover"] p,
  .st-key-barre_reglages [data-testid="stPopover"] button > div > div:last-child:not(:first-child),
  .st-key-barre_reglages [data-testid="stPopover"] button [data-testid="stIconMaterial"]:last-of-type:not(:first-of-type)
    {{ display:none; }}
  .st-key-barre_reglages [data-testid="stPopover"] button {{ padding-inline:.6rem; }}
  .st-key-barre_reglages [data-testid="stElementContainer"]:has(.tn-etat) {{ position:absolute; }}
  .st-key-choix_saison {{ width:10rem !important; }}
  .tn-etat {{ position:fixed; right:.7rem; bottom:.7rem; z-index:95; pointer-events:none; }}
  /* Les CINQ entrees tiennent a 360 px : une entree hors de l'ecran, sans rien
     qui l'annonce, n'existe pas. */
  .st-key-barre [data-testid="stPageLink-NavLink"] {{ padding:.5rem .15rem .4rem; margin-bottom:0; }}
  .st-key-barre [data-testid="stPageLink-NavLink"] p {{ font-size:.9rem; }}
  .tn-mesures {{ grid-auto-flow:row; grid-template-columns:repeat(2,minmax(0,1fr)); row-gap:.9rem; column-gap:1.2rem; }}
  .tn-mesure strong {{ font-size:1.75rem; }}
  .tn-affiche {{ flex-direction:column; gap:1rem; padding:1rem; }}
  .tn-affiche .geant {{ font-size:clamp(3.2rem,18vw,5rem); }}
  .tn-affiche dl {{ text-align:left; width:100%; justify-content:space-between; gap:.6rem; }}
  .tn-affiche dd {{ font-size:1.3rem; }}
  .tn-titre {{ flex-wrap:wrap; row-gap:.1rem; }}
  .tn-titre span {{ text-align:left; }}
  .tn-carnet .rang {{ grid-template-columns:minmax(0,1.3fr) repeat(2,minmax(0,1fr)) 3.8rem; }}
  .tn-carnet .loin {{ display:none; }}
  .st-key-connexion {{ margin-top:7vh; padding:1.4rem 1.2rem 1.2rem; }}
  .tn-enseigne {{ font-size:2.1rem; }}
}}
@media (max-width:380px) {{
  .st-key-barre [data-testid="stPageLink-NavLink"] {{ padding-inline:.05rem; }}
  .st-key-barre [data-testid="stPageLink-NavLink"] p {{ font-size:.82rem; }}
}}
@media (prefers-reduced-motion:reduce) {{ * {{ transition:none !important; }}
  .tn-rouleau .bande, .scatterlayer {{ animation:none !important; }} }}
@media print {{
  .st-key-barre_reglages, [data-testid="stHeader"], [data-testid="stButton"] {{ display:none !important; }}
  [class*="st-key-carte_"], .tn-mesures {{ break-inside:avoid; }}
  .tn-rouleau {{ display:none; }} .tn-lu {{ position:static; clip-path:none; width:auto; height:auto; }}
}}
</style>"""
