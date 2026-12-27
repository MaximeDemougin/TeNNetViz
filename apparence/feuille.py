"""LA feuille de style. Injectee une fois par passage, depuis `app.py`.

Les accroches sont les classes que Streamlit derive des cles (`st-key-…`) et
ses `data-testid`, jamais ses classes generees : celles-ci changent a chaque
version, et le site en ligne ne tourne pas forcement sur celle du verrou.

Tout ce que le site dessine lui-meme porte le prefixe `tn-`.
"""

from __future__ import annotations

from apparence.eclat import ECLAT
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
:root {{ color-scheme:{'light' if theme == 'light' else 'dark'}; }}

/* ── Le cadre de la page ─────────────────────────────────────────── */
/* L'entete de Streamlit est POSEE sur notre barre, transparente et sur toute
   la largeur : sans cette regle, elle prend tous les clics du menu. Seuls ses
   propres boutons doivent encore repondre. */
[data-testid="stHeader"] {{ background:transparent; height:3.4rem; }}
[data-testid="stHeader"], [data-testid="stHeader"] * {{ pointer-events:none; }}
[data-testid="stHeader"] button, [data-testid="stHeader"] button *,
[data-testid="stMainMenu"], [data-testid="stMainMenu"] * {{ pointer-events:auto; }}
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
[data-testid="stExpandSidebarButton"] {{ display:none; }}
[data-testid="stMainBlockContainer"] {{ padding:0 1.75rem 4rem; max-width:1560px; }}
h1 {{ letter-spacing:-.018em; padding:0 0 .5rem !important; text-wrap:balance; }}
h2, h3 {{ letter-spacing:-.01em; padding-bottom:0 !important; }}
a:focus-visible, button:focus-visible {{
  outline:2px solid var(--accent); outline-offset:2px; }}
/* Dans une fenetre, Streamlit rapetisse les titres sous le texte courant. */
[role="dialog"] h3 {{ font-size:1.3rem !important; }}
[role="dialog"] h4 {{ font-size:1.05rem !important; }}
[data-testid="stMetricValue"] {{ font-size:1.55rem; font-weight:600; letter-spacing:-.02em; }}

/* ── La barre du haut ────────────────────────────────────────────── */
[data-testid="stLayoutWrapper"]:has(> .st-key-barre) {{ position:sticky; top:0; z-index:90; }}
.st-key-barre {{ background:var(--fond); border-bottom:1px solid var(--trait);
  margin:0 -1.75rem .9rem; padding:0 4.2rem 0 1.75rem; min-height:3.4rem;
  width:calc(100% + 3.5rem) !important; max-width:none !important; flex-wrap:nowrap !important; gap:.2rem !important; }}
.st-key-barre [data-testid="stPageLink-NavLink"] {{ background:none !important;
  padding:.95rem .75rem .85rem; border-radius:0; border-bottom:2px solid transparent; }}
.st-key-barre [data-testid="stPageLink-NavLink"] p {{ color:var(--encre2); font-weight:520;
  font-size:.96rem; white-space:nowrap; transition:color .12s; }}
.st-key-barre [data-testid="stPageLink-NavLink"]:hover p {{ color:var(--encre); }}
.st-key-barre [class*="st-key-nav_actif"] [data-testid="stPageLink-NavLink"] {{
  border-bottom-color:var(--accent); }}
.st-key-barre [class*="st-key-nav_actif"] [data-testid="stPageLink-NavLink"] p {{
  color:var(--encre); font-weight:650; }}
[data-testid="stLayoutWrapper"]:has(> .st-key-barre_reglages) {{ margin-left:auto; }}
.st-key-barre_reglages > [data-testid="stElementContainer"]:has(.tn-etat),
.st-key-barre_reglages [data-testid="stHtml"] {{ width:auto !important; flex:none; }}
.st-key-barre_reglages {{ flex:none !important; width:auto !important;
  flex-wrap:nowrap !important; align-items:center; }}
.st-key-barre_reglages button {{ white-space:nowrap; }}
.st-key-barre > [data-testid="stElementContainer"]:first-child {{ flex:none; width:auto !important; }}
.st-key-barre > :first-child, .st-key-barre > :first-child > * {{ width:auto !important; flex:none; }}
.st-key-choix_saison {{ width:10.6rem !important; }}
.tn-marque {{ display:flex; align-items:center; gap:.5rem; margin-right:1.1rem;
  font-variation-settings:"wdth" 112; font-weight:720; font-size:1.06rem;
  letter-spacing:-.01em; color:var(--encre); white-space:nowrap; }}
.tn-marque img {{ width:1.85rem; height:1.85rem; }}
.tn-etat {{ display:inline-block; font-size:.87rem; font-weight:600; padding:.18rem .55rem; border-radius:.3rem;
  white-space:nowrap; background:var(--alerte-voile); color:var(--alerte-texte); }}

/* Le direct a deux moities ; elles se choisissent comme les vues ailleurs. */
.st-key-sous_nav [data-testid="stPageLink-NavLink"] {{ background:none; padding:.35rem .8rem;
  border:1px solid var(--trait); border-radius:.4rem; }}
.st-key-sous_nav [class*="-nav_direct_0"] a, .st-key-sous_nav [class*="nav_actif_direct_0"] a {{
  border-radius:.4rem 0 0 .4rem !important; }}
.st-key-sous_nav [class*="_direct_1"] a {{ border-radius:0 .4rem .4rem 0 !important; margin-left:-1px; }}
.st-key-sous_nav [data-testid="stPageLink-NavLink"] * {{ overflow:visible; text-overflow:clip; }}
.st-key-sous_nav [class*="nav_actif"] [data-testid="stPageLink-NavLink"] {{
  background:var(--accent-voile); border-color:var(--accent); }}

/* ── L'entete d'une page ─────────────────────────────────────────── */
.tn-tete {{ display:flex; align-items:baseline; gap:.9rem; flex-wrap:wrap; }}
.tn-tete p {{ margin:0; color:var(--encre2); font-size:.95rem; }}
.tn-note {{ color:var(--encre2); font-size:.87rem; line-height:1.5; max-width:96ch; margin:0; }}
.tn-titre {{ display:flex; justify-content:space-between; align-items:baseline; gap:1rem;
  margin:0; }}
.tn-titre b {{ font-weight:650; font-size:1.05rem; letter-spacing:-.008em; }}
.tn-titre span {{ color:var(--encre2); font-size:.87rem; text-align:right; }}

/* ── Un panneau : ce qui se lit ensemble ─────────────────────────── */
[class*="st-key-carte_"] {{ background:var(--carte); border-radius:.6rem;
  padding:1rem 1.2rem 1.1rem; gap:.7rem !important; }}
[class*="st-key-carte_"] [class*="st-key-carte_"] {{ padding:0; background:none; }}

/* ── Les chiffres de tete ────────────────────────────────────────── */
.tn-mesures {{ display:grid; grid-auto-flow:column; grid-auto-columns:minmax(0,1fr);
  background:var(--carte); border-radius:.6rem; padding:1rem 0; }}
.tn-mesures.nue {{ background:none; padding:0; }}
.tn-mesures:has(> .tn-heros) {{ grid-auto-flow:row; grid-template-columns:1.75fr 1fr 1fr 1fr; }}
.tn-mesure {{ padding:0 1.2rem; border-left:1px solid var(--trait); min-width:0; }}
.tn-mesure:first-child {{ border-left:0; }}
.tn-mesures.nue .tn-mesure:first-child {{ padding-left:0; }}
.tn-mesure > span {{ display:block; color:var(--encre2); font-size:.87rem; white-space:nowrap;
  overflow:hidden; text-overflow:ellipsis; }}
.tn-mesure strong {{ display:block; font-weight:650; font-size:1.62rem; line-height:1.25;
  letter-spacing:-.012em; word-spacing:.1em; font-variation-settings:"wdth" 92; white-space:nowrap; }}
.tn-mesure small {{ display:block; color:var(--encre2); font-size:.87rem; white-space:nowrap;
  overflow:hidden; text-overflow:ellipsis; }}
.tn-heros strong {{ font-size:3.35rem; line-height:1.08; letter-spacing:-.035em;
  font-variation-settings:"wdth" 86; }}
.gain {{ color:var(--gain-texte) !important; }}
.perte {{ color:var(--perte-texte) !important; }}
.muet {{ color:var(--encre3) !important; }}

/* ── Les listes : une ligne, un pari ─────────────────────────────── */
.tn-liste {{ display:grid; font-size:.93rem; }}
.tn-liste > div, .tn-liste > a {{ display:grid; align-items:center; column-gap:.85rem;
  padding:.5rem 0; border-top:1px solid var(--trait); color:inherit;
  text-decoration:none; min-width:0; }}
.tn-liste > :first-child {{ border-top:0; }}
.tn-liste > a:hover {{ background:var(--voile); }}
.tn-liste .groupe {{ display:block; color:var(--encre2); font-size:.87rem; font-weight:600;
  padding:.7rem 0 .25rem; }}
.tn-liste .deux {{ min-width:0; }}
.tn-liste .deux b, .tn-liste .deux i {{ display:block; font-style:normal; font-weight:500;
  white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
.tn-liste .deux i {{ color:var(--encre2); font-size:.87rem; font-weight:400; }}
.tn-liste .deux b {{ white-space:normal; display:-webkit-box; -webkit-box-orient:vertical;
  -webkit-line-clamp:2; line-height:1.35; }}
.tn-liste .deux b em {{ font-style:normal; font-weight:400; color:var(--encre2); }}
.tn-liste .chiffre {{ text-align:right; font-variant-numeric:tabular-nums; white-space:nowrap; }}
.tn-liste .chiffre i {{ display:block; font-style:normal; color:var(--encre2); font-size:.87rem; }}
.tn-paris > * {{ grid-template-columns:3.1rem minmax(0,1fr) auto auto; }}
.tn-resultats > * {{ grid-template-columns:minmax(0,1fr) auto; }}
.tn-points > * {{ grid-template-columns:.6rem minmax(0,1fr); align-items:start; }}
.tn-points u {{ width:.55rem; height:.55rem; border-radius:50%; margin-top:.42rem;
  text-decoration:none; background:var(--gain); }}
.tn-points u.surveiller {{ background:var(--alerte); }}
.tn-points u.agir {{ background:var(--perte); }}
.tn-points b {{ font-weight:600; }}
.tn-points p {{ margin:0; color:var(--encre2); font-size:.87rem; line-height:1.4; }}

/* Un bouton-texte dans un panneau : une ligne, pas un bloc. */
[class*="st-key-carte_"] [data-testid="stBaseButton-tertiary"],
[class*="st-key-carte_"] [data-testid="stBaseLinkButton-tertiary"] {{ min-height:1.9rem; padding:0;
  color:var(--encre2); }}
[class*="st-key-carte_"] [data-testid="stBaseButton-tertiary"] p,
[class*="st-key-carte_"] [data-testid="stBaseLinkButton-tertiary"] p {{ font-size:.88rem;
  text-decoration:underline; text-decoration-color:var(--trait); text-underline-offset:.22em; }}
[class*="st-key-carte_"] [data-testid="stBaseButton-tertiary"]:hover p {{ color:var(--encre);
  text-decoration-color:var(--accent); }}

/* ── La fiche d'un pari ──────────────────────────────────────────── */
.tn-fiche {{ display:grid; gap:.55rem; }}
.tn-fiche .ligne {{ display:flex; justify-content:space-between; gap:.8rem;
  color:var(--encre2); font-size:.87rem; min-width:0; }}
.tn-fiche .ligne span {{ overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }}
.tn-fiche .ligne a {{ display:inline-block; padding:.4rem .3rem; margin:-.4rem 0; }}
.tn-fiche .camps {{ display:grid; gap:.1rem; }}
.tn-fiche .camps div {{ display:flex; align-items:center; gap:.5rem; color:var(--encre2);
  font-size:1rem; min-width:0; }}
.tn-fiche .camps div span {{ overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }}
.tn-fiche .camps .choisi {{ color:var(--encre); font-weight:650; }}
.tn-fiche .camps .choisi::after {{ content:attr(data-mot); font-size:.87rem; font-weight:600;
  color:var(--gain-texte); background:var(--gain-voile); border-radius:.25rem;
  padding:.08rem .4rem; flex:none; }}
.tn-fiche dl {{ display:grid; grid-template-columns:repeat(4,auto); justify-content:space-between;
  gap:.1rem .9rem; margin:0; border-top:1px solid var(--trait); padding-top:.55rem; }}
.tn-fiche dl, .tn-fiche dd {{ margin:0 !important; padding-inline:0 !important; }}
.tn-fiche dl > div {{ min-width:0; }}
.tn-fiche dt {{ color:var(--encre2); font-size:.87rem; font-weight:400; white-space:nowrap; }}
.tn-fiche dd {{ margin:0; font-weight:600; font-variant-numeric:tabular-nums; white-space:nowrap; }}

/* ── Le face-a-face d'un match a venir ───────────────────────────── */
.tn-duel {{ display:grid; gap:.5rem; }}
.tn-duel .rang {{ display:grid; grid-template-columns:minmax(0,1fr) 3rem 3rem 4rem;
  align-items:baseline; column-gap:.5rem; padding:.28rem .5rem; margin:0 -.5rem;
  border-radius:.35rem; font-variant-numeric:tabular-nums; }}
.tn-duel .rang > * {{ text-align:right; white-space:nowrap; }}
.tn-duel .rang > :first-child {{ text-align:left; overflow:hidden; text-overflow:ellipsis; }}
.tn-duel .rang.tete {{ color:var(--encre2); font-size:.87rem; padding-bottom:0; }}
.tn-duel .rang.occasion {{ background:var(--gain-voile); }}
.tn-duel .rang.occasion > :first-child {{ font-weight:650; }}

/* ── Le carnet d'un marche ───────────────────────────────────────── */
.tn-carnet {{ display:grid; gap:.35rem; font-variant-numeric:tabular-nums; }}
.tn-carnet .rang {{ display:grid; grid-template-columns:minmax(0,1.5fr) repeat(6,minmax(0,1fr)) 3.9rem;
  gap:2px; align-items:stretch; }}
.tn-carnet .rang > b {{ font-weight:600; align-self:center; overflow:hidden; font-size:.93rem;
  line-height:1.2; padding-right:.4rem; display:-webkit-box; -webkit-box-orient:vertical;
  -webkit-line-clamp:2; overflow-wrap:anywhere; }}
.tn-carnet .rang.tete {{ color:var(--encre2); font-size:.87rem; text-align:center; }}
.tn-carnet .prix {{ text-align:center; padding:.28rem .1rem; border-radius:.25rem;
  background:var(--creux); font-weight:600; font-size:.92rem; line-height:1.15; }}
.tn-carnet .prix i {{ display:block; font-style:normal; font-weight:400; font-size:.87rem;
  color:var(--encre2); }}
.tn-carnet .prix.back {{ box-shadow:inset 0 -2px 0 var(--back); }}
.tn-carnet .prix.lay {{ box-shadow:inset 0 -2px 0 var(--lay); }}
.tn-carnet .ev {{ align-self:center; text-align:right; font-weight:600; font-size:.9rem; }}

/* ── Divers ──────────────────────────────────────────────────────── */
.tn-etiquette {{ display:inline-block; font-size:.87rem; font-weight:600; padding:.1rem .45rem;
  border-radius:.25rem; background:var(--creux); color:var(--encre2); white-space:nowrap; }}
.tn-etiquette.gain {{ background:var(--gain-voile); }}
.tn-etiquette.perte {{ background:var(--perte-voile); }}
.tn-etiquette.alerte {{ background:var(--alerte-voile); color:var(--alerte-texte); }}
.tn-vide {{ padding:1.4rem 0; color:var(--encre2); font-size:.95rem; line-height:1.5; }}
.tn-vide b {{ display:block; color:var(--encre); font-weight:600; font-size:1.02rem; }}
.tn-lecture {{ border-left:3px solid var(--neutre); padding:.1rem 0 .1rem .8rem;
  color:var(--encre2); font-size:.92rem; line-height:1.5; max-width:84ch; }}
.tn-lecture b {{ color:var(--encre); font-weight:600; }}
.tn-lecture.bas {{ border-left-color:var(--perte); }}
.tn-lecture.haut {{ border-left-color:var(--alerte); }}
[data-testid="stSegmentedControl"] button, [data-testid="stButtonGroup"] button {{ font-weight:520; }}
/* Le choix fait s'ecrit a l'encre : la couleur est sur le bord et le fond. En
   vert sur un voile vert, c'etait le bouton le MOINS lisible de sa rangee. */
[data-testid="stBaseButton-segmented_controlActive"] p, [data-testid="stBaseButton-pillsActive"] p,
[data-testid="stButtonGroup"] button[data-selected="true"] p {{  /* depuis Streamlit 1.6x */
  color:var(--encre) !important; font-weight:640; }}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] * {{ opacity:1; color:var(--encre2) !important; }}
[data-testid="stSliderThumbValue"], [data-testid="stSliderThumbValue"] * {{ color:var(--encre) !important; }}
/* La liste defile : ce qui depasse s'estompe au lieu d'etre tranche net, et
   redevient net en bas de course. Sans rien a faire defiler, aucun effet. */
@keyframes tn-fondu {{
  0%, 88% {{ -webkit-mask-size:100% calc(100% - 3.2rem), 100% 3.2rem; mask-size:100% calc(100% - 3.2rem), 100% 3.2rem; }}
  100% {{ -webkit-mask-size:100% 100%, 100% 0; mask-size:100% 100%, 100% 0; }} }}
@supports (animation-timeline:scroll()) {{ .st-key-defile_en_jeu {{
  -webkit-mask:linear-gradient(#000,#000) top/100% 100% no-repeat, linear-gradient(#000,transparent) bottom/100% 0 no-repeat;
  mask:linear-gradient(#000,#000) top/100% 100% no-repeat, linear-gradient(#000,transparent) bottom/100% 0 no-repeat;
  animation:tn-fondu linear both; animation-timeline:scroll(self); }} }}
/* L'encre des graphiques suit le theme sans attendre un nouveau calcul. */
.js-plotly-plot .gridlayer path {{ stroke:var(--grille) !important; }}
.js-plotly-plot .zerolinelayer path {{ stroke:var(--neutre) !important; }}
.js-plotly-plot .xtick text, .js-plotly-plot .ytick text, .js-plotly-plot .legendtext,
.js-plotly-plot .xtitle, .js-plotly-plot .ytitle {{ fill:var(--encre2) !important; }}
.js-plotly-plot .annotation-text {{ fill:var(--encre) !important; }}
[data-testid="stExpander"] details {{ border-color:var(--trait); background:none; }}

/* Un message qui informe ne crie pas ; une erreur garde sa couleur. */
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]) {{
  background:var(--carte); color:var(--encre2); }}
[data-testid="stAlertContentInfo"] {{ color:var(--encre2); }}
/* Les tournois du direct : les memes panneaux que le reste du site. */
div[class*="st-key-carte-"] {{ background:var(--carte); border-color:transparent; border-radius:.6rem; }}

/* ── Etroit ──────────────────────────────────────────────────────── */
@media (max-width:1180px) {{
  .tn-mesure {{ padding:0 .8rem; }}
  .tn-mesure strong {{ font-size:1.35rem; }}
  .tn-heros strong {{ font-size:2.6rem; }}
  .st-key-barre [data-testid="stPageLink-NavLink"] {{ padding-left:.5rem; padding-right:.5rem; }}
  .tn-marque {{ margin-right:.4rem; }}
  .tn-marque span {{ display:none; }}
}}
@media (max-width:820px) {{
  /* 16 px : la taille ou l'on lit sans approcher le telephone, et sous
     laquelle iOS agrandit la page des qu'on touche un champ. */
  html {{ font-size:16px !important; }}
  /* Un doigt, pas un pointeur. */
  [data-testid="stSegmentedControl"] button, [data-testid="stButtonGroup"] button,
  [data-testid="stMain"] [data-testid="stButton"] button,
  [data-testid="stPopover"] button,
  [class*="st-key-carte_"] [data-testid="stBaseButton-tertiary"],
  [class*="st-key-carte_"] [data-testid="stBaseLinkButton-tertiary"] {{ min-height:2.75rem; }}
  [data-testid="stMainBlockContainer"] {{ padding:0 1rem 4rem; }}
  /* Deux rangees : la marque et les reglages, puis le menu, qui defile. */
  .st-key-barre {{ margin:0 -1rem .7rem; padding:.35rem 1rem 0; width:calc(100% + 2rem) !important;
    flex-wrap:wrap !important; row-gap:0 !important; }}
  .tn-marque {{ margin:0; }}
  [data-testid="stLayoutWrapper"]:has(> .st-key-barre_nav) {{ order:3; width:100%; flex:none; }}
  .st-key-barre_nav {{ overflow-x:auto; flex-wrap:nowrap !important; scrollbar-width:none;
    width:100% !important; }}
  .st-key-barre_reglages {{ padding-right:2.2rem; gap:.35rem !important; }}
  /* Reste l'icone : ni le mot, ni le chevron. */
  .st-key-barre_reglages [data-testid="stPopover"] p,
  .st-key-barre_reglages [data-testid="stPopover"] button > div > div:last-child:not(:first-child),
  .st-key-barre_reglages [data-testid="stPopover"] button [data-testid="stIconMaterial"]:last-of-type:not(:first-of-type)
    {{ display:none; }}
  .st-key-barre_reglages [data-testid="stPopover"] button {{ padding-inline:.6rem; }}
  .st-key-barre_reglages [data-testid="stElementContainer"]:has(.tn-etat) {{ position:absolute; }}
  .st-key-choix_saison {{ width:10rem !important; }}
  .tn-etat {{ position:fixed; right:.7rem; bottom:.7rem; z-index:95; pointer-events:none; background:var(--alerte);
    color:#14100c; }}
  /* Les CINQ entrees tiennent a 360 px : une entree hors de l'ecran, sans rien
     qui l'annonce, n'existe pas. */
  .st-key-barre_nav {{ justify-content:space-between; gap:0 !important; }}
  .st-key-barre [data-testid="stPageLink-NavLink"] {{ padding:.55rem .2rem .6rem; }}
  .st-key-barre [data-testid="stPageLink-NavLink"] p {{ font-size:.875rem; letter-spacing:-.01em; }}
  .tn-mesures {{ grid-auto-flow:row; grid-template-columns:1fr 1fr; row-gap:1rem; }}
  .tn-mesures .tn-mesure:nth-child(odd) {{ border-left:0; }}
  .tn-mesure small {{ white-space:normal; }}
  .tn-mesures:has(> .tn-heros) {{ grid-template-columns:repeat(3,minmax(0,1fr)); }}
  .tn-mesures .tn-heros {{ grid-column:1 / -1; }}
  .tn-mesures .tn-heros ~ .tn-mesure {{ border-left:1px solid var(--trait); padding:0 .7rem; }}
  .tn-mesures .tn-heros + .tn-mesure {{ border-left:0; padding-left:0; }}
  .tn-heros ~ .tn-mesure strong {{ font-size:1.18rem; }}
  .tn-heros strong {{ font-size:2.9rem; }}
  .tn-titre {{ flex-wrap:wrap; row-gap:.1rem; }}
  .tn-titre span {{ text-align:left; }}
  .tn-fiche dl {{ grid-template-columns:repeat(4,auto); column-gap:.5rem; }}
  .tn-carnet .rang {{ grid-template-columns:minmax(0,1.3fr) repeat(2,minmax(0,1fr)) 3.6rem; }}
  .tn-carnet .loin {{ display:none; }}
}}
@media (max-width:380px) {{
  .st-key-barre [data-testid="stPageLink-NavLink"] {{ padding-inline:.1rem; }}
  .st-key-barre [data-testid="stPageLink-NavLink"] p {{ font-size:.82rem; letter-spacing:-.015em; }}
}}
@media (prefers-reduced-motion:reduce) {{ * {{ transition:none !important; }} }}
@media print {{
  .st-key-barre_reglages, [data-testid="stHeader"], [data-testid="stButton"] {{ display:none !important; }}
  [class*="st-key-carte_"], .tn-mesures {{ border:1px solid var(--trait); break-inside:avoid; }}
}}
{ECLAT}
</style>"""
