<script>
  // Les gains, contre l'attendu. On la survole pour lire un pari, on la touche
  // pour le garder, on glisse pour choisir une periode.
  import { argent } from '../lib/etat.svelte.js';
  import { bande, creux } from '../lib/calculs.js';
  import { JOUR, borner, date, nombre } from '../lib/format.js';
  let { paris, mode = 'match', peaks = true, drawdown = false, hasard = false, survol = $bindable(null), choisi = null, choisir, periode } = $props();
  let cv, W = $state(0), H = $state(0), geste = $state.raw(null);
  const HAUT = 56, BAS = 30, DROITE = 16;

  const points = $derived.by(() => {
    let c = 0, a = 0;
    const b = hasard ? bande(paris) : null, z = drawdown ? creux(paris)?.serie : null;
    const p = paris.map((o, i) => ({ o, c: (c += o.gain), a: (a += o.attendu), h: b?.[i] ?? 0, d: z?.[i] ?? 0, x: mode === 'match' ? i + 1 : mode === 'horaire' ? o.t / JOUR : o.jour }));
    return mode === 'jour' ? [...new Map(p.map((q) => [q.x, q])).values()] : p;
  });
  const plan = $derived.by(() => {
    if (!points.length || !W) return null;
    const v = points.flatMap((p) => [p.c, p.a + p.h, p.a - p.h, p.d]), hi = Math.max(0, ...v), lo = Math.min(0, ...v), x0 = mode === 'match' ? 0 : points[0].x, x1 = points.at(-1).x;
    const gauche = 14 + 8 * Math.max(...[hi, lo].map((n) => nombre(n).length)), X = (x) => gauche + ((x - x0) / (x1 - x0 || 1)) * (W - gauche - DROITE), Y = (y) => HAUT + ((hi - y) / (hi - lo || 1)) * (H - HAUT - BAS);
    return { hi, lo, x0, x1, X, Y, gauche };
  });
  const pres = (x) => { const { X } = plan; let a = 0, b = points.length - 1; while (b - a > 1) { const m = (a + b) >> 1; if (X(points[m].x) < x) a = m; else b = m; } return x - X(points[a].x) < X(points[b].x) - x ? points[a] : points[b]; };

  $effect(() => {
    if (!cv || !W || !H) return;
    const r = Math.min(devicePixelRatio || 1, 2), c = cv.getContext('2d');
    if (cv.width !== Math.round(W * r) || cv.height !== Math.round(H * r)) { cv.width = Math.round(W * r); cv.height = Math.round(H * r); }
    c.setTransform(r, 0, 0, r, 0, 0); c.clearRect(0, 0, W, H); c.font = '400 14px "Source Sans 3"';
    if (!plan) { c.fillStyle = '#a6acb8'; c.fillText('Aucun pari avec ces filtres.', 20, 34); return; }
    const { hi, lo, x0, x1, X, Y, gauche } = plan, pas = [0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000].find((p) => (hi - lo) / p < 8) ?? 10000;
    c.lineWidth = 1; c.textAlign = 'right';
    for (let k = Math.ceil(lo / pas); k * pas <= hi; k++) { const y = Y(k * pas) + 0.5; c.strokeStyle = k ? 'rgb(255 255 255 / 0.08)' : 'rgb(255 255 255 / 0.24)'; c.beginPath(); c.moveTo(gauche, y); c.lineTo(W - DROITE, y); c.stroke(); c.fillStyle = '#a6acb8'; c.fillText(nombre(k * pas, pas < 1 ? 1 : 0), gauche - 8, y + 4); }
    c.textAlign = 'center';
    if (mode === 'match') { const p = [5, 10, 20, 50, 100, 200, 500, 1000].find((q) => x1 / q < (W < 500 ? 5 : 8)) ?? 2000; for (let v = 0; v <= x1; v += p) c.fillText(nombre(v), X(v), H - 9); }
    else { const p = Math.max(1, Math.ceil((x1 - x0) / (W < 500 ? 4 : 8))); for (let v = Math.ceil(x0); v <= x1; v += p) c.fillText(date(v), borner(X(v), gauche + 16, W - 26), H - 9); }
    if (geste?.b !== undefined) { const [a, b] = [geste.a, geste.b].sort((m, n) => m - n); c.fillStyle = 'rgb(50 178 150 / 0.18)'; c.fillRect(a, HAUT - 6, b - a, H - HAUT - BAS + 6); }
    const suivre = (f, neuf = true) => { if (neuf) c.beginPath(); if (mode === 'match') c.moveTo(X(0), Y(0)); points.forEach((p, i) => (i || mode === 'match' ? c.lineTo(X(p.x), Y(f(p))) : c.moveTo(X(p.x), Y(f(p))))); };
    if (hasard) { suivre((p) => p.a + p.h); for (let i = points.length - 1; i >= 0; i--) c.lineTo(X(points[i].x), Y(points[i].a - points[i].h)); c.closePath(); c.fillStyle = 'rgb(96 165 250 / 0.12)'; c.fill(); }
    if (drawdown) { suivre((p) => p.d); c.lineTo(X(x1), Y(0)); c.lineTo(X(x0), Y(0)); c.fillStyle = 'rgb(240 96 95 / 0.15)'; c.fill(); suivre((p) => p.d); c.strokeStyle = '#f0605f'; c.lineWidth = 1.2; c.stroke(); }
    suivre((p) => p.a); c.strokeStyle = '#e6e8ec'; c.lineWidth = 1.2; c.setLineDash([7, 6]); c.stroke(); c.setLineDash([]);
    suivre((p) => p.c); c.strokeStyle = '#32b296'; c.lineWidth = 2; c.lineJoin = 'round'; c.stroke();
    if (peaks && points.length > 2) {
      const h = points.reduce((a, b) => (b.c > a.c ? b : a)), b = points.reduce((a, q) => (q.c < a.c ? q : a));
      c.textAlign = 'left'; c.lineWidth = 1;
      for (const [p, nom, teinte, s] of [[h, 'Plus haut', '#46c9ac', -1], [b, 'Plus bas', '#f47a79', 1]]) {
        if (s > 0 && p.c >= 0) continue;
        const t = `${nom} ${argent(p.c)}`, l = c.measureText(t).width + 14, px = X(p.x), py = Y(p.c), x = borner(px - l / 2, gauche + 2, W - DROITE - l), y = borner(py + s * 34, HAUT - 12, H - BAS - 14);
        c.strokeStyle = teinte; c.beginPath(); c.moveTo(px, py + s * 4); c.lineTo(px, y); c.stroke(); c.fillStyle = '#14161b'; c.beginPath(); c.roundRect(x, y - 12, l, 23, 4); c.fill(); c.stroke(); c.fillStyle = teinte; c.fillText(t, x + 7, y + 4);
      }
    }
    const q = survol ?? points.find((p) => p.o === choisi);
    if (q) { const px = X(q.x); c.strokeStyle = 'rgb(255 255 255 / 0.42)'; c.lineWidth = 1; c.beginPath(); c.moveTo(px, HAUT - 6); c.lineTo(px, H - BAS); c.stroke(); c.fillStyle = '#32b296'; c.strokeStyle = '#fff'; c.lineWidth = 2; c.beginPath(); c.arc(px, Y(q.c), 5, 0, 7); c.fill(); c.stroke(); }
  });

  // Un pari survole AVANT un filtre n'existe plus apres.
  $effect(() => { points; survol = null; });
  const x = (e) => e.clientX - cv.getBoundingClientRect().left;
  function poser(e) { if (plan) { cv.setPointerCapture(e.pointerId); geste = { a: borner(x(e), plan.gauche, W - DROITE) }; survol = pres(x(e)); } }
  function bouger(e) { if (!plan) return; const v = x(e); if (geste && (geste.b !== undefined || Math.abs(v - geste.a) > 6)) geste = { ...geste, b: borner(v, plan.gauche, W - DROITE) }; survol = pres(v); }
  function lever() {
    if (!geste) return;
    const g = geste; geste = null;
    if (g.b !== undefined) { const [a, b] = [pres(g.a), pres(g.b)].sort((m, n) => m.x - n.x); periode([a.o.jour, b.o.jour]); } else if (survol) choisir(survol.o);
  }
  const quitter = () => { survol = null; geste = null; };
  function clavier(e) {
    const s = { ArrowLeft: -1, ArrowRight: 1, PageDown: -20, PageUp: 20 }[e.key];
    if (e.key === 'Escape') return choisir(null);
    if (!s || !points.length) return;
    e.preventDefault();
    const i = points.findIndex((p) => p.o === choisi);
    choisir(points[borner((i < 0 ? points.length - (s < 0 ? 0 : 1) : i) + s, 0, points.length - 1)].o, true);
  }
</script>

<div class="cadre" bind:clientWidth={W} bind:clientHeight={H}>
  <canvas bind:this={cv} tabindex="0" aria-label="Courbe des gains. Flèches gauche et droite pour passer d'un pari à l'autre." onpointerdown={poser} onpointermove={bouger} onpointerup={lever} onpointercancel={quitter} onpointerleave={quitter} onkeydown={clavier}></canvas>
  <p class="legende"><span class="g">Gains</span><span class="t">Attendu</span>{#if hasard}<span class="h">Part du hasard</span>{/if}{#if drawdown}<span class="d">Drawdown</span>{/if}</p>
</div>

<style>
  .cadre { border: 1px solid var(--trait2); border-radius: 12px; position: relative; height: 420px; } canvas { position: absolute; inset: 0; width: 100%; height: 100%; touch-action: pan-y; cursor: crosshair; }
  .legende { position: absolute; top: 9px; right: 16px; display: flex; gap: 16px; font-size: 15px; pointer-events: none; } .legende span { display: flex; align-items: center; gap: 7px; } .legende span::before { content: ''; width: 20px; border-top: 2px solid var(--vert); } .legende .t::before { border-top: 1.5px dashed var(--encre); } .legende .d::before { border-color: var(--rouge); } .legende .h::before { border: 0; height: 11px; background: rgb(96 165 250 / 0.3); border-radius: 2px; }
  @media (max-width: 900px) { .cadre { height: 330px; } .legende { gap: 11px; font-size: 14px; } }
</style>
