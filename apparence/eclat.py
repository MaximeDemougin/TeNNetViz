"""Ce qui brille -- et rien d'autre.

L'idee : un court en session de nuit. La lumiere vient d'en haut, de deux
projecteurs ; les panneaux l'accrochent par leur bord superieur ; le chiffre et
la courbe sont ce qu'elle eclaire. Les tableaux, eux, restent sobres : c'est
parce qu'ils le sont que le reste se voit.

Le mouvement repond a quelque chose : l'arrivee sur une page (UNE fois), un
survol, ou un match qui se joue vraiment. `prefers-reduced-motion` l'eteint.
"""

ECLAT = """
/* ── Les projecteurs ─────────────────────────────────────────────── */
[data-testid="stApp"] { background:
  radial-gradient(58rem 32rem at 10% -12%, var(--projecteur1), transparent 72%),
  radial-gradient(54rem 30rem at 94% -10%, var(--projecteur2), transparent 72%),
  var(--fond) !important; }
/* Le verre de la barre vit dans un calque A PART : pose sur la barre meme, le
   flou servirait de repere a tout ce qu'elle contient de fixe, et l'etiquette
   du bas de l'ecran remontait sur le menu du telephone. */
/* Presque opaque : le texte qui defile dessous ne se melange pas au menu. */
.st-key-barre { background:none; position:relative; }
.st-key-barre::before { content:""; position:absolute; inset:0; z-index:-1;
  background:color-mix(in srgb, var(--fond) 94%, transparent);
  -webkit-backdrop-filter:blur(16px) saturate(1.5); backdrop-filter:blur(16px) saturate(1.5); }
.tn-marque img { filter:drop-shadow(0 0 9px var(--lueur)); }
.st-key-barre [class*="st-key-nav_actif"] [data-testid="stPageLink-NavLink"] {
  border-image:linear-gradient(90deg, var(--eclat1), var(--eclat2)) 1;
  box-shadow:0 10px 18px -10px var(--lueur); }

/* ── Les panneaux : un liseré qui prend la lumiere ───────────────── */
[class*="st-key-carte_"], .tn-mesures:not(.nue), div[class*="st-key-carte-"] {
  background-color:var(--carte); border:1px solid transparent;
  background-image:linear-gradient(180deg, var(--carte-haut), var(--carte) 9rem),
    linear-gradient(172deg, var(--lisere-vif), var(--lisere) 26%, var(--lisere));
  background-origin:border-box; background-clip:padding-box, border-box;
  border-radius:.85rem; box-shadow:0 22px 44px -28px var(--ombre); }
[class*="st-key-carte_"] [class*="st-key-carte_"] { background:none; border:0; box-shadow:none; }

/* Au survol, une fiche se leve et un reflet la traverse. */
[class*="st-key-carte_pari_"], [class*="st-key-carte_avenir_"], [class*="st-key-carte_ws_"] {
  position:relative; overflow:hidden;
  transition:transform .28s cubic-bezier(.2,.8,.2,1), box-shadow .28s; }
[class*="st-key-carte_pari_"]::after, [class*="st-key-carte_avenir_"]::after,
[class*="st-key-carte_ws_"]::after { content:""; position:absolute; inset:0; pointer-events:none;
  background:linear-gradient(105deg, transparent 40%, rgba(255,255,255,.10) 50%, transparent 60%);
  transform:translateX(-110%); }
[class*="st-key-carte_pari_"]:hover, [class*="st-key-carte_avenir_"]:hover,
[class*="st-key-carte_ws_"]:hover { transform:translateY(-3px);
  box-shadow:0 26px 46px -24px var(--ombre), 0 0 0 1px var(--lisere-vif), 0 0 34px -6px var(--lueur); }
[class*="st-key-carte_pari_"]:hover::after, [class*="st-key-carte_avenir_"]:hover::after,
[class*="st-key-carte_ws_"]:hover::after { transform:translateX(110%); transition:transform .7s ease-out; }

/* ── Les chiffres ────────────────────────────────────────────────── */
/* Le degrade est reserve au chiffre de tete : a 20 px il mange les bords. */
.tn-heros strong.gain, .tn-heros strong.gain em, .tn-heros strong.gain .fixe {
  background:linear-gradient(180deg, var(--eclat1) 12%, var(--eclat2) 88%);
  -webkit-background-clip:text; background-clip:text; -webkit-text-fill-color:transparent; }
.tn-heros strong.perte, .tn-heros strong.perte em, .tn-heros strong.perte .fixe {
  background:linear-gradient(180deg, var(--braise1) 8%, var(--braise2) 88%);
  -webkit-background-clip:text; background-clip:text; -webkit-text-fill-color:transparent; }
.tn-heros strong { font-size:4.4rem; line-height:1.04; }
.tn-heros strong.gain { filter:drop-shadow(0 6px 26px color-mix(in srgb, var(--lueur) 55%, transparent)); }

/* Le chiffre de tete roule comme un tableau de score, une fois, a l'arrivee.
   Chaque case porte son chiffre cache pour en garder la largeur exacte. */
.tn-rouleau { background:none !important; user-select:none; }
.tn-rouleau .case { display:inline-block; position:relative; overflow:hidden;
  height:1.04em; vertical-align:top; }
.tn-rouleau .case > b { visibility:hidden; font-weight:inherit; }
.tn-rouleau .bande { position:absolute; left:0; right:0; top:0; text-align:center;
  transform:translateY(calc(var(--d) * -10%));
  animation:tn-rouler 1.25s cubic-bezier(.16,.9,.25,1) backwards;
  animation-delay:calc(var(--n) * 70ms); }
.tn-rouleau .bande em { display:block; height:1.04em; font-style:normal; }
@keyframes tn-rouler { from { transform:translateY(0); } }
.tn-lu { position:absolute; width:1px; height:1px; overflow:hidden; clip-path:inset(50%);
  white-space:nowrap; }

/* ── Les courbes ─────────────────────────────────────────────────── */
.st-key-g_accueil .scatterlayer, .st-key-g_courbe .scatterlayer,
.st-key-g_un_joueur .scatterlayer { animation:tn-reveler 1.5s cubic-bezier(.35,0,.15,1) backwards; }
@keyframes tn-reveler { from { clip-path:inset(-12% 100% -12% 0); } to { clip-path:inset(-12% -4% -12% 0); } }
.st-key-g_accueil .js-line, .st-key-g_un_joueur .js-line { filter:drop-shadow(0 0 5px var(--lueur)); }
/* Le bout de la courbe : trois battements, puis il se tait. On anime le TRAIT
   du point ; toucher a `transform` l'enverrait en haut a gauche du graphique. */
.st-key-g_accueil .scatterlayer .trace:last-of-type .points path,
.st-key-g_courbe .scatterlayer .trace:last-of-type .points path {
  stroke:var(--gain) !important; stroke-opacity:.35; stroke-width:5px !important;
  animation:tn-battre 1.6s ease-out 1.4s 3; }
@keyframes tn-battre { from { stroke-width:2px; stroke-opacity:.75; }
  to { stroke-width:30px; stroke-opacity:0; } }
.js-plotly-plot .barlayer .point path { transition:filter .15s; }
.js-plotly-plot .barlayer .point:hover path { filter:brightness(1.25) drop-shadow(0 0 8px var(--lueur)); }

/* ── Ce qui se joue maintenant ───────────────────────────────────── */
.tn-vivant { display:inline-block; position:relative; width:.55rem; height:.55rem;
  border-radius:50%; background:var(--eclat2); margin-right:.5rem; vertical-align:.08em; }
.tn-vivant::after { content:""; position:absolute; inset:0; border-radius:50%;
  background:var(--eclat2); animation:tn-onde 1.9s cubic-bezier(0,0,.2,1) infinite; }
@keyframes tn-onde { 0% { transform:scale(1); opacity:.7; } 80%, 100% { transform:scale(3.4); opacity:0; } }

/* ── Les commandes ───────────────────────────────────────────────── */
[data-testid="stBaseButton-segmented_controlActive"], [data-testid="stBaseButton-pillsActive"],
[data-testid="stButtonGroup"] button[data-selected="true"] {
  background-image:linear-gradient(180deg, var(--accent-voile), transparent) !important;
  box-shadow:0 0 18px -4px var(--lueur), inset 0 1px 0 var(--lisere-vif); }
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"] {
  background:linear-gradient(100deg, #17C796, #0FA9A0) !important; border:0 !important;
  color:#04211A !important; box-shadow:0 10px 26px -10px var(--lueur), inset 0 1px 0 rgba(255,255,255,.45);
  transition:transform .18s, box-shadow .18s, filter .18s; }
[data-testid="stBaseButton-primary"] p, [data-testid="stBaseButton-primaryFormSubmit"] p { font-weight:650; }
[data-testid="stBaseButton-primary"]:hover, [data-testid="stBaseButton-primaryFormSubmit"]:hover {
  transform:translateY(-1px); filter:brightness(1.08);
  box-shadow:0 14px 34px -8px var(--lueur), inset 0 1px 0 rgba(255,255,255,.55); }
[role="dialog"] { background:linear-gradient(180deg, var(--carte-haut), var(--fond) 16rem) !important;
  box-shadow:0 0 0 1px var(--lisere-vif), 0 40px 90px -20px rgba(0,0,0,.7) !important; }

/* ── L'accueil et la connexion ───────────────────────────────────── */
.st-key-tete_accueil { justify-content:space-between; }
.st-key-scene { position:fixed !important; inset:0; z-index:0; pointer-events:none; }
.st-key-scene iframe { position:fixed; inset:0; width:100vw !important; height:100vh !important; }
.st-key-connexion { position:relative; z-index:1; margin-top:15vh; padding:2rem 2rem 1.6rem;
  border-radius:1.1rem; border:1px solid rgba(160,245,220,.26);
  background:rgba(10,18,21,.62); color-scheme:dark;
  -webkit-backdrop-filter:blur(20px) saturate(1.4); backdrop-filter:blur(20px) saturate(1.4);
  box-shadow:0 40px 90px -30px #000, 0 0 60px -18px rgba(43,227,168,.45); }
.st-key-connexion label p { color:#C9D6D5 !important; }
.tn-enseigne { display:flex; align-items:center; gap:.9rem; color:#F2FAF8; font-size:2.3rem;
  font-weight:730; letter-spacing:-.03em; font-variation-settings:"wdth" 114; }
.tn-enseigne img { width:62px; height:62px; filter:drop-shadow(0 0 16px rgba(43,227,168,.6)); }

@media (max-width:1180px) { .tn-heros strong { font-size:3.3rem; } }
@media (max-width:820px) { .tn-heros strong { font-size:3.5rem; }
  .st-key-connexion { margin-top:9vh; padding:1.5rem 1.2rem 1.2rem; } }
@media (prefers-reduced-motion:reduce) {
  .tn-rouleau .bande, .scatterlayer, .scatterlayer .points path, .tn-vivant::after {
    animation:none !important; }
  [class*="st-key-carte_"]:hover { transform:none; } }
@media print { [data-testid="stApp"] { background:none !important; }
  .tn-rouleau { display:none; } .tn-lu { position:static; clip-path:none; width:auto; height:auto; } }
"""
