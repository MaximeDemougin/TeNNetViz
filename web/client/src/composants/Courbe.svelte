<script>
  // Les gains, pari apres pari, contre l'attendu. Changer de filtre ne remplace
  // pas la courbe : elle se transforme. Toucher un point ouvre le pari dans la
  // liste ; glisser a la souris choisit une periode.
  import Emo from './Emo.svelte';
  import { Tween } from 'svelte/motion';
  import { cubicOut } from 'svelte/easing';
  import { Z90, bande, creux, regrouper } from '../lib/calculs.js';
  import { bulle, cacher, montrer, survol } from '../lib/bulle.svelte.js';
  import { argent, etat, precis } from '../lib/etat.svelte.js';
  import { MOIS, borner, cote, date, nombre, ton } from '../lib/format.js';
  import { garder, lireGarde } from '../lib/garde.js';
  import { calme } from '../lib/mouvement.js';
  let { paris, choisir, periode } = $props();
  let L = $state(0), svg = $state(), geste = $state.raw(null), vise = $state.raw(null), attendu = $state(true), cone = $state(lireGarde('avec-cone') === '1'), baisses = $state(false), detail = $state(false);
  const G = 56, D = 16, H = 340, HAUT = 14, BAS = 30, N = 900, W = $derived(Math.max(0, L - 24)), uid = $props.id();

  // Peu de paris : on part de zero, sinon un seul pari ne dessine rien.
  const off = $derived(paris.length < 40 ? 1 : 0), cumul = $derived.by(() => { let c = 0, a = 0; const C = off ? [0] : [], A = off ? [0] : []; for (const o of paris) { C.push((c += o.gain)); A.push((a += o.attendu)); } return { C, A }; });
  /** Le cone de chance : autour de l'attendu, la zone ou l'on se trouve neuf fois
      sur dix SI le modele voit juste ; une fois sur deux, dans sa partie foncee. */
  const demi = $derived(cone ? [...(off ? [0] : []), ...bande(paris)] : []), MOITIE = 0.6745 / Z90;
  /** Le groupe vise dans le tableau, pose sur la meme echelle : sa part de la courbe. */
  const fantome = $derived.by(() => { const v = etat.vise; if (!v || etat.estFiltre(v.dimension, v.nom)) return null; let c = 0, k = 0; const F = off ? [0] : []; for (const o of paris) { if (o.g[v.dimension] === v.nom) { c += o.gain; k++; } F.push(c); } return k ? { C: F, fin: c, nom: v.nom, couleur: { ATP: 'var(--atp)', WTA: 'var(--wta)', Doubles: 'var(--dbl)' }[v.nom] ?? 'var(--encre)' } : null; });
  const cible = $derived.by(() => {
    const { C, A } = cumul, prendre = (v) => Array.from({ length: N }, (_, i) => { const x = (i / (N - 1)) * Math.max(0, v.length - 1), k = Math.floor(x); return (v[k] ?? 0) + ((v[k + 1] ?? v[k] ?? 0) - (v[k] ?? 0)) * (x - k); });
    const tout = [0, ...C, ...(attendu || cone ? A : []), ...(cone ? A.flatMap((v, i) => [v - demi[i], v + demi[i]]) : []), ...(fantome?.C ?? [])], b = tout.reduce((m, v) => Math.max(m, v), 0), a = tout.reduce((m, v) => Math.min(m, v), 0), e = (b - a || 1) * 0.05;
    return { c: prendre(C), a: prendre(A), d: cone ? prendre(demi) : new Array(N).fill(0), hi: b + e, lo: a - e };
  });
  const T = Tween.of(() => cible, { duration: calme ? 0 : 620, easing: cubicOut, interpolate: (p, q) => (u) => { const m = (x, y) => y.map((v, i) => x[i] + (v - x[i]) * u); return { c: m(p.c, q.c), a: m(p.a, q.a), d: m(p.d, q.d), hi: p.hi + (q.hi - p.hi) * u, lo: p.lo + (q.lo - p.lo) * u }; } });
  const place = (i) => G + (i / Math.max(1, paris.length - 1 + off)) * (W - G - D), X = (i) => place(i + off), Y = $derived((v) => HAUT + ((T.current.hi - v) / (T.current.hi - T.current.lo)) * (H - HAUT - BAS));
  const px = $derived((i) => (G + (i / (N - 1)) * (W - G - D)).toFixed(1)), trace = (v, deb = 'M') => v.map((y, i) => `${i ? 'L' : deb}${px(i)} ${Y(y).toFixed(1)}`).join('');
  /** Ou tombe zero, de haut en bas : la courbe change de couleur en le passant. */
  const nul = $derived(borner((Y(0) - HAUT) / (H - HAUT - BAS), 0, 1));
  const zone = (k) => { const { a, d } = T.current; return `${trace(a.map((v, i) => v + d[i] * k))}${a.map((v, i) => `L${px(N - 1 - i)} ${Y(a[N - 1 - i] - d[N - 1 - i] * k).toFixed(1)}`).join('')}Z`; };
  const ligne = $derived(W ? trace(T.current.c) : ''), haut = $derived.by(() => { let m = 0; return T.current.c.map((v) => (m = Math.max(m, v))); });
  const gradues = $derived.by(() => { const e = cible.hi - cible.lo, p = 10 ** Math.floor(Math.log10(e / 4)), pas = [1, 2.5, 5, 10].map((k) => k * p).find((q) => e / q <= 4) ?? e, out = []; for (let k = Math.ceil(cible.lo / pas); k * pas <= cible.hi; k++) out.push(k * pas); return out; });
  const sommet = $derived.by(() => { let k = -1, m = 0; cumul.C.forEach((v, i) => { if (v > m) { m = v; k = i; } }); return k < 0 ? null : { k, v: m, texte: `Sommet ${nombre(m, m < 20 ? 1 : 0)}` }; });
  /** L'etiquette se met a gauche du sommet quand il touche le bord, au-dessus sinon. */
  const pilule = $derived.by(() => { if (!sommet) return null; const x = place(sommet.k), v = Y(sommet.v), l = sommet.texte.length * 8 + 14, bord = x > W - l - 40; return { l, v, x: bord ? x - l - 12 : borner(x - l / 2, G, W - D - l), y: bord ? v - 13 : Math.max(0, v - 36) }; });
  /** Ce que sont les traits, ecrit dessus plutot qu'en legende ; jamais l'un sur l'autre. */
  const mots = $derived.by(() => {
    if (W < 460 || !paris.length) return [];
    const a = cumul.A.at(-1), d = demi.at(-1) ?? 0, pris = pilule ? [pilule.v] : [Y(cumul.C.at(-1))], out = [];
    const poser = (t, y, c) => { if (y > HAUT + 12 && y < H - BAS - 6 && pris.every((p) => Math.abs(p - y) > 24)) { pris.push(y); out.push({ t, y, c }); } };
    if (attendu || cone) poser(`Attendu ${nombre(a, Math.abs(a) < 20 ? 1 : 0)}`, Y(a) - 12, 'mot');
    if (cone) { poser('9 fois sur 10', Y(a + d * 0.74), 'mot'); poser('1 fois sur 2', Y(a + d * MOITIE * 0.55), 'mot'); }
    return out;
  });
  const pire = $derived.by(() => { const c = baisses && creux(paris); return c && c.pire < 0 ? { i: c.serie.indexOf(c.pire), v: c.pire } : null; });
  /** Un repere au premier pari de chaque mois (ou jour), tant qu'ils ne se touchent pas. */
  const reperes = $derived.by(() => {
    if (!paris.length) return [];
    const long = paris.at(-1).jour - paris[0].jour > 62, ans = paris.at(-1).jour - paris[0].jour > 400, out = []; let avant = null, bout = -99;
    paris.forEach((o, i) => { const d = new Date(o.t), k = long ? d.getUTCFullYear() * 12 + d.getUTCMonth() : o.jour; if (k === avant) return; avant = k; const x = Math.min(X(i), W - 34); if (x - bout < (long ? 58 : 76)) return; bout = x; out.push([x, long ? (ans && d.getUTCMonth() === 0 ? String(d.getUTCFullYear()) : MOIS[d.getUTCMonth()]) : date(o.jour)]); });
    return out;
  });

  const barres = $derived.by(() => { const jours = paris.length ? paris.at(-1).jour - paris[0].jour : 0, dim = jours <= 45 ? 'Jour' : jours <= 750 ? 'Semaine' : 'Mois', l = regrouper(paris, dim).reverse(), m = l.reduce((a, g) => Math.max(a, Math.abs(g.gain)), 0) || 1; return { dim, l: l.map((g) => ({ nom: g.nom, gain: g.gain, n: g.paris, per: g.liste[0].periode[dim], h: Math.max(2, (Math.abs(g.gain) / m) * 36) })), w: (W - G - D) / Math.max(l.length, 6) }; });

  const spectre = $derived(fantome && W ? fantome.C.map((v, i) => `${i ? 'L' : 'M'}${place(i).toFixed(1)} ${Y(v).toFixed(1)}`).join('') : '');
  const pointe = $derived.by(() => { if (etat.pointe === null || vise !== null) return null; const i = paris.findIndex((o) => o.rang === etat.pointe); return i < 0 ? null : { x: X(i), y: Y(cumul.C[i + off]) }; });
  const chance = (i) => (cone ? [['9 fois sur 10', `${argent(cumul.A[i] - demi[i])} à ${argent(cumul.A[i] + demi[i])}`]] : []);
  const dire = (o, c, i) => ({ classe: o.circuit, titre: o.joueur, sous: `contre ${o.adverse}, ${date(o.jour)}`, lignes: [[o.gain > 0 ? 'Gagné' : 'Perdu', precis(o.gain), ton(o.gain)], ['Cote', cote(o.cote)], ['Total ce jour-là', argent(c), ton(c)], ...chance(i)] });
  const pres = (x) => borner(Math.round(((x - G) / (W - G - D)) * Math.max(1, paris.length - 1 + off)) - off, 0, paris.length - 1), ou = (e) => borner(e.clientX - svg.getBoundingClientRect().left, G, W - D);
  $effect(() => { paris; vise = null; });
  function poser(e) { if (!paris.length) return; svg.setPointerCapture(e.pointerId); geste = { a: ou(e), b: ou(e), d: 0, souris: e.pointerType === 'mouse' }; vise = pres(ou(e)); }
  function bouger(e) { if (!paris.length) return; const x = ou(e); if (geste) geste = { ...geste, b: x, d: Math.max(geste.d, Math.abs(x - geste.a)) }; vise = pres(x); if (geste?.d >= 6 && geste.souris) cacher(svg); else if (e.pointerType === 'mouse') montrer(svg, dire(paris[vise], cumul.C[vise + off], vise + off), e); }
  function lever() { const g = geste; geste = null; if (!g) return; if (g.d < 6) { if (vise !== null) choisir(paris[vise]); } else if (g.souris) { const [a, b] = [pres(g.a), pres(g.b)].sort((m, n) => m - n); periode([paris[a].jour, paris[b].jour]); } if (!g.souris) vise = null; }
  const quitter = () => { vise = null; geste = null; cacher(svg); };
  function clavier(e) {
    const s = { ArrowLeft: -1, ArrowRight: 1, PageUp: 20, PageDown: -20 }[e.key];
    if (e.key === 'Enter' && vise !== null) return choisir(paris[vise]); if (e.key === 'Escape') return quitter(); if (!s || !paris.length) return;
    e.preventDefault(); vise = borner((vise ?? paris.length) + s, 0, paris.length - 1);
  }
</script>

<div class="ct">
  <header><h2><Emo de="Évolution des gains" />Évolution des gains</h2><button type="button" class="pp" aria-pressed={attendu} onclick={() => (attendu = !attendu)}><s class="t"></s>Attendu</button><button type="button" class="pp" aria-pressed={cone} onclick={() => { cone = !cone; garder('avec-cone', cone ? '1' : '0'); }} {@attach survol(() => ({ titre: 'Cône de chance', sous: 'Si le modèle voit juste, tu es dedans neuf fois sur dix.' }), null, null, 'dessus')}><s class="k"></s>Cône</button><button type="button" class="pp" aria-pressed={baisses} onclick={() => (baisses = !baisses)}><s class="b"></s>Baisses</button><button type="button" class="pp" aria-pressed={detail} onclick={() => (detail = !detail)}>{{ Jour: 'Par jour', Semaine: 'Par semaine', Mois: 'Par mois' }[barres.dim]}</button></header>
  <div class="cadre" bind:clientWidth={L}>
    {#if W && paris.length}
      <svg data-geste bind:this={svg} class={{ ailleurs: fantome, lu: vise !== null }} width={W} height={H} tabindex="0" role="slider" aria-label="Parcourir les paris. Entrée ouvre le pari." aria-valuemin="1" aria-valuemax={paris.length} aria-valuenow={(vise ?? paris.length - 1) + 1} aria-valuetext={vise === null ? 'dernier pari' : `${paris[vise].joueur}, ${date(paris[vise].jour)}`} onpointerdown={poser} onpointermove={bouger} onpointerup={lever} onpointercancel={quitter} onpointerleave={quitter} onblur={quitter} onkeydown={clavier}>
        <defs><linearGradient id="{uid}z" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1={HAUT} y2={H - BAS}><stop stop-color="var(--vert)" stop-opacity="0.13" /><stop offset={nul} stop-color="var(--vert)" stop-opacity="0.13" /><stop offset={nul} stop-color="var(--rouge)" stop-opacity="0.16" /><stop offset="1" stop-color="var(--rouge)" stop-opacity="0.16" /></linearGradient><linearGradient id="{uid}l" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1={HAUT} y2={H - BAS}><stop offset={nul} stop-color="var(--vert)" /><stop offset={nul} stop-color="var(--rouge)" /></linearGradient><clipPath id="{uid}c"><rect x="0" y="-20" width={vise === null ? W + 20 : X(vise)} height={H + 20} /></clipPath></defs>
        {#each gradues as v (v)}<g class="gr" style:transform="translateY({Y(v)}px)"><line x1={G} x2={W - D} class={{ zero: Math.abs(v) < 1e-9 }} /><text x={G - 12} y="5" text-anchor="end">{nombre(v, Math.abs(gradues[1] - gradues[0]) < 1 ? 1 : 0)}</text></g>{/each}
        {#each reperes as [x, t], i (i)}<text {x} y={H - 6}>{t}</text>{/each}
        <g class="fondu">{#if cone}<path class="cone" d={zone(1)} /><path class="cone" d={zone(MOITIE)} />{/if}<g clip-path="url(#{uid}c)"><path class="aire" d="{ligne}L{W - D} {Y(0)}L{G} {Y(0)}Z" fill="url(#{uid}z)" /></g>
          {#if baisses}<path class="creux" d="{trace(haut)}{trace([...T.current.c].reverse()).replace(/[ML]([\d.]+)/g, (_, x) => `L${(G + (W - D) - x).toFixed(1)}`)}Z" />{/if}
          {#if attendu || cone}<path class="attendu" d={trace(T.current.a)} />{/if}
          {#if vise !== null}<path class="gains apres" stroke="url(#{uid}l)" d={ligne} />{/if}<g clip-path="url(#{uid}c)"><path class="gains trait" stroke="url(#{uid}l)" pathLength="1" d={ligne} /></g>
          {#if vise === null}<circle class={['onde', { bas: cumul.C.at(-1) < 0 }]} cx={W - D} cy={Y(T.current.c[N - 1])} r="6" /><circle class={{ bas: cumul.C.at(-1) < 0 }} cx={W - D} cy={Y(T.current.c[N - 1])} r="6" />{/if}
          {#if pilule && vise === null && !fantome}{#if sommet.k < cumul.C.length - 1}<circle cx={place(sommet.k)} cy={pilule.v} r="5" />{/if}<g class="pilule" style:transform="translate({pilule.x}px, {pilule.y}px)"><text x={pilule.l / 2} y="18" text-anchor="middle">{sommet.texte}</text></g>{/if}
          {#if vise === null && !fantome}{#each mots as m (m.t)}<text class={m.c} x={W - D - 14} y={m.y} text-anchor="end">{m.t}</text>{/each}{/if}
          {#if pire}<text class="pire" x={borner(X(pire.i), G + 60, W - 70)} y={Math.min(Y(cumul.C[pire.i + off]) + 24, H - 30)} text-anchor="middle">{argent(pire.v)}</text>{/if}</g>
        {#if fantome}{#key fantome.nom}<path class="spectre" pathLength="1" style:stroke={fantome.couleur} d={spectre} />{/key}<g class="nomf" style:transform="translate({W - D}px, {Y(fantome.fin)}px)"><circle r="6" style:fill={fantome.couleur} /><text x="-14" y={fantome.fin >= 0 ? -13 : 25} text-anchor="end" style:fill={fantome.couleur}>{fantome.nom} {argent(fantome.fin)}</text></g>{/if}
        {#if pointe}<g class="cible" style:transform="translate({pointe.x}px, {pointe.y}px)"><circle class="onde" r="8" /><circle r="7" class="doigt" /></g>{/if}
        {#if geste?.souris && geste.d >= 6}<rect class="choix" x={Math.min(geste.a, geste.b)} width={Math.abs(geste.b - geste.a)} y={HAUT} height={H - BAS - HAUT} rx="8" />{/if}
        {#if vise !== null}<line class="fil" x1={X(vise)} x2={X(vise)} y1={HAUT} y2={H - BAS} /><circle cx={X(vise)} cy={Y(cumul.C[vise + off])} r="7" class="doigt" />{/if}
      </svg>
      {#if vise !== null && !bulle.dit}<p class="bulle" style:left="{borner(X(vise) + 8, 120, W - 100)}px"><b>{paris[vise].joueur}</b> {date(paris[vise].jour)} <b class={cumul.C[vise + off] < 0 ? 'r' : 'v'}>{argent(cumul.C[vise + off])}</b></p>{/if}
      <!-- Les memes chiffres sont dans le tableau, au clavier : ici, un raccourci a la souris. -->
      {#if detail}<svg class="sem" width={W} height="78" role="img" aria-label="Gains par {barres.dim.toLowerCase()}"><line class="zero" x1={G} x2={W - D} y1="39" y2="39" />
        {#each barres.l as g, i (i)}<rect class={{ moins: g.gain < 0 }} style:--i={i} x={G + i * barres.w + barres.w * 0.1} width={barres.w * 0.8} y={g.gain > 0 ? 39 - g.h : 39} height={g.h} rx="3" onclick={() => periode(g.per)} role="presentation" {@attach survol(() => ({ titre: g.nom, lignes: [['Gains', argent(g.gain), ton(g.gain)], ['Paris', nombre(g.n)]] }))} />{/each}</svg>{/if}
    {:else}<p class="vide">Aucun pari réglé avec ces filtres.</p>{/if}
  </div>
</div>

<style>
  s { width: 14px; border-top: 2.5px solid var(--rouge); text-decoration: none; } s.t { border-top: 2.5px dashed var(--bleu-clair); } s.k { height: 13px; border: 0; background: var(--bleu); clip-path: polygon(0 50%, 100% 0, 100% 100%); } [aria-pressed='false'] s { opacity: 0.45; }
  .cadre { position: relative; padding: 0 16px 16px 8px; min-height: 356px; } .vide { display: grid; place-items: center; height: 340px; } svg { display: block; touch-action: pan-y; cursor: crosshair; outline-offset: -2px; overflow: visible; } .sem { margin-top: 6px; }
  text { font-size: 15px; font-weight: 400; fill: var(--e3); } line { stroke: var(--grille); } .zero { stroke: var(--zero); } .gains { fill: none; stroke-width: 2.8; stroke-linejoin: round; } .trait { stroke-dasharray: 1; animation: tirer 1.3s var(--souple) backwards; } @keyframes tirer { from { stroke-dashoffset: 1; stroke-dasharray: 1; } } .aire { animation: poindre 0.9s ease 0.5s backwards; } @keyframes poindre { from { opacity: 0; } } .apres { opacity: 0.22; } .attendu { fill: none; stroke: var(--bleu-clair); stroke-width: 1.8; stroke-dasharray: 5 7; } .cone { fill: var(--bleu); opacity: 0.12; } .mot { fill: var(--bleu-clair); paint-order: stroke; stroke: color-mix(in srgb, var(--bleu) 14%, var(--carte)); stroke-width: 5; } .bas { fill: var(--rouge); } .creux { fill: color-mix(in srgb, var(--rouge) 15%, transparent); animation: poindre 0.4s; } .pire { fill: var(--rouge); font-weight: 600; }
  .fondu { transition: opacity 0.3s; } .ailleurs .fondu { opacity: 0.2; } .spectre { fill: none; stroke-width: 3; stroke-linejoin: round; stroke-dasharray: 1; animation: tirer 0.6s var(--souple); } .nomf text { font-size: 17px; font-weight: 700; paint-order: stroke; stroke: var(--carte); stroke-width: 6; animation: poindre 0.35s; } .nomf circle { stroke: var(--carte); }
  circle { fill: var(--vert); stroke: var(--carte); stroke-width: 3; } .doigt { fill: var(--encre); } .onde { stroke: none; opacity: 0; transform-box: fill-box; transform-origin: center; animation: onde 2.4s ease-out infinite; } .cible .onde { fill: var(--encre); animation-duration: 1.1s; } @keyframes onde { 0% { opacity: 0.5; transform: scale(1); } 80%, 100% { opacity: 0; transform: scale(3.4); } } .cible { transition: transform 0.35s var(--souple); }
  .fil { stroke: var(--voile3); } .choix { fill: var(--voile2); } .pilule text { fill: var(--vert); font-weight: 600; paint-order: stroke; stroke: var(--carte); stroke-width: 6; } .pilule { transition: transform 0.6s var(--souple); } .sem rect:not(.x) { fill: var(--vert); opacity: 0.6; cursor: pointer; transition: opacity 0.2s; animation: monter 0.5s var(--souple) calc(var(--i) * 8ms) backwards; transform-origin: 0 39px; } @keyframes monter { from { transform: scaleY(0); } } .sem .moins { fill: var(--rouge) !important; } .sem rect:hover { opacity: 1; }
  .bulle { position: absolute; top: -8px; transform: translateX(-50%); white-space: nowrap; background: var(--b-fond); border-radius: 99px; padding: 6px 15px; color: var(--b-e2); pointer-events: none; } .bulle b:first-child { color: var(--b-encre); } .bulle .v { color: var(--b-vert); } .bulle .r { color: var(--b-rouge); }
  @media (max-width: 900px) { header { gap: 4px !important; } h2 { width: 100%; } .pp { height: 42px; } .cadre { padding: 0 6px 10px 0; } }
</style>
