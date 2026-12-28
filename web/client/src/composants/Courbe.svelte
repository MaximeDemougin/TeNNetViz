<script>
  // Les gains, pari apres pari, contre l'attendu. Changer de filtre ne remplace
  // pas la courbe : elle se transforme. Toucher un point ouvre le pari dans la
  // liste ; glisser a la souris choisit une periode.
  import { Tween } from 'svelte/motion';
  import { cubicOut } from 'svelte/easing';
  import { creux, regrouper } from '../lib/calculs.js';
  import { argent } from '../lib/etat.svelte.js';
  import { JOUR, MOIS, borner, date, nombre } from '../lib/format.js';
  import { calme } from '../lib/mouvement.js';
  let { paris, choisir, periode } = $props();
  let L = $state(0), svg = $state(), geste = $state.raw(null), vise = $state.raw(null), gains = $state(true), attendu = $state(true), baisses = $state(false);
  const G = 50, D = 14, H = 292, HAUT = 10, BAS = 24, N = 900, W = $derived(Math.max(0, L - 26)), uid = $props.id();

  // Peu de paris : on part de zero, sinon un seul pari ne dessine rien.
  const off = $derived(paris.length < 40 ? 1 : 0), cumul = $derived.by(() => { let c = 0, a = 0; const C = off ? [0] : [], A = off ? [0] : []; for (const o of paris) { C.push((c += o.gain)); A.push((a += o.attendu)); } return { C, A }; });
  const cible = $derived.by(() => {
    const { C, A } = cumul, prendre = (v) => Array.from({ length: N }, (_, i) => { const x = (i / (N - 1)) * Math.max(0, v.length - 1), k = Math.floor(x); return (v[k] ?? 0) + ((v[k + 1] ?? v[k] ?? 0) - (v[k] ?? 0)) * (x - k); });
    const tout = [0, ...(gains || !attendu ? C : []), ...(attendu ? A : [])], b = tout.reduce((m, v) => Math.max(m, v), 0), a = tout.reduce((m, v) => Math.min(m, v), 0), e = (b - a || 1) * 0.05;
    return { c: prendre(C), a: prendre(A), hi: b + e, lo: a - e };
  });
  const T = Tween.of(() => cible, { duration: calme ? 0 : 750, easing: cubicOut, interpolate: (p, q) => (u) => { const m = (x, y) => y.map((v, i) => x[i] + (v - x[i]) * u); return { c: m(p.c, q.c), a: m(p.a, q.a), hi: p.hi + (q.hi - p.hi) * u, lo: p.lo + (q.lo - p.lo) * u }; } });
  const place = (i) => G + (i / Math.max(1, paris.length - 1 + off)) * (W - G - D), X = (i) => place(i + off), Y = $derived((v) => HAUT + ((T.current.hi - v) / (T.current.hi - T.current.lo)) * (H - HAUT - BAS));
  const px = $derived((i) => (G + (i / (N - 1)) * (W - G - D)).toFixed(1)), trace = (v, deb = 'M') => v.map((y, i) => `${i ? 'L' : deb}${px(i)} ${Y(y).toFixed(1)}`).join('');
  const ligne = $derived(W ? trace(T.current.c) : ''), haut = $derived.by(() => { let m = 0; return T.current.c.map((v) => (m = Math.max(m, v))); });
  const gradues = $derived.by(() => { const e = cible.hi - cible.lo, p = 10 ** Math.floor(Math.log10(e / 4)), pas = [1, 2.5, 5, 10].map((k) => k * p).find((q) => e / q <= 6) ?? e, out = []; for (let k = Math.ceil(cible.lo / pas); k * pas <= cible.hi; k++) out.push(k * pas); return out; });
  const sommet = $derived.by(() => { let k = -1, m = 0; cumul.C.forEach((v, i) => { if (v > m) { m = v; k = i; } }); return k < 0 ? null : { k, v: m, texte: `Sommet ${nombre(m, m < 20 ? 1 : 0)}` }; });
  /** L'etiquette se met a gauche du sommet quand il touche le bord, au-dessus sinon. */
  const pilule = $derived.by(() => { if (!sommet) return null; const x = place(sommet.k), v = Y(sommet.v), l = sommet.texte.length * 7.4 + 26, bord = x > W - l - 40; return { l, v, x: bord ? x - l - 14 : borner(x - l / 2, G, W - D - l), y: bord ? v - 13 : Math.max(0, v - 36) }; });
  const pire = $derived.by(() => { const c = baisses && creux(paris); return c && c.pire < 0 ? { i: c.serie.indexOf(c.pire), v: c.pire } : null; });
  /** Un repere au premier pari de chaque mois (ou jour), tant qu'ils ne se touchent pas. */
  const reperes = $derived.by(() => {
    if (!paris.length) return [];
    const long = paris.at(-1).jour - paris[0].jour > 62, ans = paris.at(-1).jour - paris[0].jour > 400, out = []; let avant = null, bout = -99;
    paris.forEach((o, i) => { const d = new Date(o.t), k = long ? d.getUTCFullYear() * 12 + d.getUTCMonth() : o.jour; if (k === avant) return; avant = k; const x = Math.min(X(i), W - 28); if (x - bout < (long ? 44 : 60)) return; bout = x; out.push([x, long ? (ans && d.getUTCMonth() === 0 ? String(d.getUTCFullYear()) : MOIS[d.getUTCMonth()]) : date(o.jour)]); });
    return out;
  });

  const barres = $derived.by(() => { const jours = paris.length ? paris.at(-1).jour - paris[0].jour : 0, dim = jours <= 45 ? 'Jour' : jours <= 750 ? 'Semaine' : 'Mois', l = regrouper(paris, dim).reverse(), m = l.reduce((a, g) => Math.max(a, Math.abs(g.gain)), 0) || 1; return { dim, nom: { Jour: 'jour', Semaine: 'sem.', Mois: 'mois' }[dim], l: l.map((g) => ({ nom: g.nom, gain: g.gain, per: g.liste[0].periode[dim], h: Math.max(1.5, (Math.abs(g.gain) / m) * 31) })), w: (W - G - D) / Math.max(l.length, 6) }; });

  const pres = (x) => borner(Math.round(((x - G) / (W - G - D)) * Math.max(1, paris.length - 1 + off)) - off, 0, paris.length - 1), ou = (e) => borner(e.clientX - svg.getBoundingClientRect().left, G, W - D);
  $effect(() => { paris; vise = null; });
  function poser(e) { if (!paris.length) return; svg.setPointerCapture(e.pointerId); geste = { a: ou(e), b: ou(e), d: 0, souris: e.pointerType === 'mouse' }; vise = pres(ou(e)); }
  function bouger(e) { if (!paris.length) return; const x = ou(e); if (geste) geste = { ...geste, b: x, d: Math.max(geste.d, Math.abs(x - geste.a)) }; vise = pres(x); }
  function lever() { const g = geste; geste = null; if (!g) return; if (g.d < 6) { if (vise !== null) choisir(paris[vise]); } else if (g.souris) { const [a, b] = [pres(g.a), pres(g.b)].sort((m, n) => m - n); periode([paris[a].jour, paris[b].jour]); } if (!g.souris) vise = null; }
  const quitter = () => { vise = null; geste = null; };
  function clavier(e) {
    const s = { ArrowLeft: -1, ArrowRight: 1, PageUp: 20, PageDown: -20 }[e.key];
    if (e.key === 'Enter' && vise !== null) return choisir(paris[vise]); if (e.key === 'Escape') return quitter(); if (!s || !paris.length) return;
    e.preventDefault(); vise = borner((vise ?? paris.length) + s, 0, paris.length - 1);
  }
</script>

<div class="ct">
  <header><h2>Évolution des gains</h2><button type="button" class="pp" aria-pressed={gains} onclick={() => (gains = !gains)}><s></s>Gains</button><button type="button" class="pp" aria-pressed={attendu} onclick={() => (attendu = !attendu)}><s class="t"></s>Attendu</button><button type="button" class="pp" aria-pressed={baisses} onclick={() => (baisses = !baisses)}>{#if baisses}<s class="b"></s>{/if}Baisses</button></header>
  <div class="cadre" bind:clientWidth={L}>
    {#if W && paris.length}
      <svg bind:this={svg} width={W} height={H} tabindex="0" role="slider" aria-label="Parcourir les paris. Entrée ouvre le pari." aria-valuemin="1" aria-valuemax={paris.length} aria-valuenow={(vise ?? paris.length - 1) + 1} aria-valuetext={vise === null ? 'dernier pari' : `${paris[vise].joueur}, ${date(paris[vise].jour)}`} onpointerdown={poser} onpointermove={bouger} onpointerup={lever} onpointercancel={quitter} onpointerleave={quitter} onblur={quitter} onkeydown={clavier}>
        <defs><linearGradient id="{uid}z" x1="0" y1="0" x2="0" y2="1"><stop stop-color="var(--vert)" stop-opacity="0.24" /><stop offset="1" stop-color="var(--vert)" stop-opacity="0" /></linearGradient></defs>
        {#each gradues as v (v)}<g class="gr" style:transform="translateY({Y(v)}px)"><line x1={G} x2={W - D} class={{ zero: Math.abs(v) < 1e-9 }} /><text x={G - 9} y="4" text-anchor="end">{nombre(v, Math.abs(gradues[1] - gradues[0]) < 1 ? 1 : 0)}</text></g>{/each}
        {#each reperes as [x, t], i (i)}<text {x} y={H - 5}>{t}</text>{/each}
        {#if gains}<path d="{ligne}L{W - D} {Y(0)}L{G} {Y(0)}Z" fill="url(#{uid}z)" />{/if}
        {#if baisses}<path class="creux" d="{trace(haut)}{trace([...T.current.c].reverse()).replace(/[ML]([\d.]+)/g, (_, x) => `L${(G + (W - D) - x).toFixed(1)}`)}Z" />{/if}
        {#if attendu}<path class="attendu" d={trace(T.current.a)} />{/if}
        {#if gains}<path class="gains" d={ligne} /><circle cx={W - D} cy={Y(T.current.c[N - 1])} r="5" />
          {#if pilule}{#if sommet.k < cumul.C.length - 1}<circle cx={place(sommet.k)} cy={pilule.v} r="4" />{/if}<g class="pilule" style:transform="translate({pilule.x}px, {pilule.y}px)"><rect width={pilule.l} height="26" rx="13" /><text x={pilule.l / 2} y="17.5" text-anchor="middle">{sommet.texte}</text></g>{/if}{/if}
        {#if pire}<text class="pire" x={borner(X(pire.i), G + 60, W - 70)} y={Math.min(Y(cumul.C[pire.i + off]) + 22, H - 26)} text-anchor="middle">{argent(pire.v)}</text>{/if}
        {#if geste?.souris && geste.d >= 6}<rect class="choix" x={Math.min(geste.a, geste.b)} width={Math.abs(geste.b - geste.a)} y={HAUT} height={H - BAS - HAUT} rx="6" />{/if}
        {#if vise !== null}<line class="fil" x1={X(vise)} x2={X(vise)} y1={HAUT} y2={H - BAS} /><circle cx={X(vise)} cy={Y(cumul.C[vise + off])} r="5.500" class="doigt" />{/if}
      </svg>
      {#if vise !== null}<p class="bulle" style:left="{borner(X(vise) + 8, 110, W - 92)}px"><b>{paris[vise].joueur}</b> {date(paris[vise].jour)} <b class={cumul.C[vise + off] < 0 ? 'r' : 'v'}>{argent(cumul.C[vise + off])}</b></p>{/if}
      <!-- Les memes chiffres sont dans le tableau, au clavier : ici, un raccourci a la souris. -->
      <svg class="sem" width={W} height="70" role="img" aria-label="Gains par {barres.dim.toLowerCase()}"><text x={G - 9} y="39" text-anchor="end">{barres.nom}</text><line class="zero" x1={G} x2={W - D} y1="35" y2="35" />
        {#each barres.l as g, i (i)}<rect class={{ moins: g.gain < 0 }} x={G + i * barres.w + barres.w * 0.075} width={barres.w * 0.85} y={g.gain > 0 ? 35 - g.h : 35} height={g.h} rx="2" onclick={() => periode(g.per)} role="presentation"><title>{g.nom} : {argent(g.gain)}</title></rect>{/each}</svg>
    {:else}<p class="vide">Aucun pari réglé avec ces filtres.</p>{/if}
  </div>
</div>

<style>
  header { display: flex; align-items: center; gap: 8px; padding: 14px 18px 6px; } h2 { margin-right: auto; } .pp[aria-pressed='true'] { color: var(--encre); } s { width: 14px; border-top: 2px solid var(--vert); text-decoration: none; } s.t { border-top: 2px dashed #c3c8d2; } s.b { border-color: var(--rouge); } [aria-pressed='false'] s { opacity: 0.4; }
  .cadre { position: relative; padding: 0 18px 10px 8px; min-height: 376px; } .vide { display: grid; place-items: center; height: 366px; } svg { display: block; touch-action: pan-y; cursor: pointer; outline-offset: -2px; } .sem { margin-top: 4px; overflow: visible; }
  text { font-size: 13px; font-weight: 500; fill: var(--e3); } line { stroke: #242833; } .zero { stroke: #3a404d; } .gains { fill: none; stroke: var(--vert); stroke-width: 2.2; stroke-linejoin: round; } .attendu { fill: none; stroke: #c3c8d2; stroke-width: 1.5; stroke-dasharray: 6 6; } .creux { fill: rgb(240 96 95 / 0.2); } .pire { fill: #ff8d8b; font-weight: 700; font-size: 14px; }
  circle { fill: var(--vert); stroke: var(--carte); stroke-width: 2.5; } .doigt { fill: #fff; } .fil { stroke: rgb(255 255 255 / 0.35); } .choix { fill: rgb(255 255 255 / 0.1); } .pilule rect { fill: var(--vert); } .pilule text { fill: #0c1512; font-weight: 700; font-size: 14px; } .pilule { transition: transform 0.75s var(--souple); }
  .sem rect { fill: var(--vert); transition: y 0.6s var(--souple), height 0.6s var(--souple); cursor: pointer; } .sem .moins { fill: var(--rouge); } .sem rect:hover { filter: brightness(1.3); }
  .bulle { position: absolute; top: -6px; transform: translateX(-50%); white-space: nowrap; background: var(--leve2); border-radius: 99px; padding: 5px 14px; font-size: 14px; color: var(--e2); pointer-events: none; box-shadow: 0 6px 20px rgb(0 0 0 / 0.4); } .bulle b:first-child { color: var(--encre); }
  @media (max-width: 900px) { header { padding: 12px 12px 6px; gap: 6px; flex-wrap: wrap; } h2 { width: 100%; } .pp { height: 40px; padding: 0 14px; } .cadre { padding: 0 4px 8px 0; } }
</style>
