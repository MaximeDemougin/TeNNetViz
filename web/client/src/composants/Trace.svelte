<script>
  // La saison, d'un trait. Changer de sujet ne remplace pas la courbe : elle se
  // TRANSFORME. On la parcourt du doigt, on la touche pour ouvrir le pari.
  import { Tween } from 'svelte/motion';
  import { cubicOut } from 'svelte/easing';
  import { bande } from '../lib/calculs.js';
  import { JOUR, MOIS, borner, date } from '../lib/format.js';
  let { paris, couleur = 'var(--vert)', attendu = false, survol = $bindable(null), choisir, periode } = $props();
  let W = $state(0), H = $state(0), svg, geste = $state.raw(null);
  const N = 150, HAUT = 16, BAS = 30, uid = $props.id();

  const points = $derived.by(() => { let c = 0, a = 0; const h = bande(paris); return paris.map((o, i) => ({ o, t: o.jour + (o.t % JOUR) / JOUR, c: (c += o.gain), a: (a += o.attendu), h: h[i] })); });
  const x0 = $derived(points.length ? Math.floor(points[0].t) : 0), x1 = $derived(points.length ? Math.max(points.at(-1).t, x0 + 1) : 1);
  /** Toujours autant de points : c'est ce qui permet de passer d'une courbe a l'autre. */
  const cible = $derived.by(() => {
    const c = new Array(N), a = new Array(N), h = new Array(N); let k = -1;
    for (let i = 0; i < N; i++) { const t = x0 + (i / (N - 1)) * (x1 - x0); while (k < points.length - 1 && points[k + 1].t <= t + 1e-9) k++; const p = points[k]; c[i] = p?.c ?? 0; a[i] = p?.a ?? 0; h[i] = p?.h ?? 0; }
    if (points.length) { c[N - 1] = points.at(-1).c; a[N - 1] = points.at(-1).a; }
    const v = attendu ? [...c, ...a.map((x, i) => x + h[i]), ...a.map((x, i) => x - h[i])] : c, hi = Math.max(0, ...v), lo = Math.min(0, ...v), e = hi - lo || 1, n = (x) => (hi - x) / e;
    return { c: c.map(n), haut: a.map((x, i) => n(x + h[i])), bas: a.map((x, i) => n(x - h[i])), a: a.map(n), zero: n(0), lo };
  });
  const entre = (A, B) => (u) => { const m = (p, q) => q.map((v, i) => p[i] + (v - p[i]) * u); return { c: m(A.c, B.c), a: m(A.a, B.a), haut: m(A.haut, B.haut), bas: m(A.bas, B.bas), zero: A.zero + (B.zero - A.zero) * u, lo: B.lo }; };
  const T = Tween.of(() => cible, { duration: matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 850, easing: cubicOut, interpolate: entre });
  const X = $derived((i) => (i / (N - 1)) * W), Y = $derived((n) => HAUT + n * (H - HAUT - BAS));
  /** Adoucie, mais elle passe par chaque point : aucune bosse inventee. */
  function trace(v, debut = 'M') {
    const n = v.length, pas = W / (N - 1), y = v.map(Y), p = [], m = [];
    for (let i = 0; i < n - 1; i++) p.push(y[i + 1] - y[i]);
    m.push(p[0]); for (let i = 1; i < n - 1; i++) m.push(p[i - 1] * p[i] <= 0 ? 0 : (2 * p[i - 1] * p[i]) / (p[i - 1] + p[i])); m.push(p[n - 2]);
    let d = `${debut}0 ${y[0].toFixed(1)}`;
    for (let i = 0; i < n - 1; i++) d += `C${(X(i) + pas / 3).toFixed(1)} ${(y[i] + m[i] / 3).toFixed(1)} ${(X(i + 1) - pas / 3).toFixed(1)} ${(y[i + 1] - m[i + 1] / 3).toFixed(1)} ${X(i + 1).toFixed(1)} ${y[i + 1].toFixed(1)}`;
    return d;
  }
  const ligne = $derived(W && H ? trace(T.current.c) : ''), zone = $derived(W && H && attendu ? `${trace(T.current.haut)}L${W} ${Y(T.current.bas[N - 1])}${[...T.current.bas].map((v, i) => [i, v]).reverse().map(([i, v]) => `L${X(i).toFixed(1)} ${Y(v).toFixed(1)}`).join('')}Z` : '');
  const mois = $derived.by(() => {
    const jours = x1 - x0, out = [];
    if (jours > 50) { const d = new Date(x0 * JOUR), pas = [1, 2, 3, 6, 12].find((n) => (W * n) / (jours / 30.4) >= 48) ?? 12, large = jours > 400; for (let k = 0; ; k += pas) { const t = Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + k, 1) / JOUR; if (t > x1) break; out.push([borner(((t - x0) / jours) * W, 0, W - 30), large && (d.getUTCMonth() + k) % 12 === 0 ? `${d.getUTCFullYear() + (d.getUTCMonth() + k) / 12}` : MOIS[(d.getUTCMonth() + k) % 12]]); } }
    else { const pas = Math.max(1, Math.ceil(jours / (W < 600 ? 3 : 6))); for (let t = x0; t <= x1; t += pas) out.push([borner(((t - x0) / jours) * W, 0, W - 44), date(t)]); }
    return out;
  });

  const pos = (p) => { const i = borner(((p.t - x0) / (x1 - x0)) * (N - 1), 0, N - 1), k = Math.min(Math.floor(i), N - 2), v = T.current.c; return { x: (i / (N - 1)) * W, y: Y(v[k] + (v[k + 1] - v[k]) * (i - k)) }; };
  const pres = (x) => { const t = x0 + (x / W) * (x1 - x0); let a = 0, b = points.length - 1; while (b - a > 1) { const m = (a + b) >> 1; if (points[m].t < t) a = m; else b = m; } return t - points[a].t < points[b].t - t ? points[a] : points[b]; };
  const la = $derived(survol && points.includes(survol) ? pos(survol) : null);
  $effect(() => { points; survol = null; });
  const x = (e) => borner(e.clientX - svg.getBoundingClientRect().left, 0, W);
  function poser(e) { if (!points.length) return; svg.setPointerCapture(e.pointerId); geste = { a: x(e), souris: e.pointerType === 'mouse', d: 0 }; survol = pres(x(e)); }
  function bouger(e) { if (!points.length) return; const v = x(e); if (geste) geste = { ...geste, b: v, d: Math.max(geste.d, Math.abs(v - geste.a)) }; survol = pres(v); }
  function lever() {
    const g = geste; geste = null; if (!g) return;
    if (g.d < 6) { if (survol) choisir(survol.o); } else if (g.souris) { const [a, b] = [pres(g.a), pres(g.b)].sort((m, n) => m.t - n.t); periode([a.o.jour, b.o.jour]); }
    if (!g.souris) survol = null;
  }
  const quitter = () => { survol = null; geste = null; };
  function clavier(e) {
    const s = { ArrowLeft: -1, ArrowRight: 1, PageUp: 20, PageDown: -20 }[e.key];
    if (e.key === 'Enter' && survol) return choisir(survol.o); if (e.key === 'Escape') return quitter(); if (!s || !points.length) return;
    e.preventDefault(); const i = survol ? points.indexOf(survol) : points.length; survol = points[borner(i + s, 0, points.length - 1)];
  }
</script>

<div class="cadre" style:--couleur={couleur} bind:clientWidth={W} bind:clientHeight={H}>
  <svg bind:this={svg} width={W} height={H} tabindex="0" role="slider" aria-label="Parcourir les paris de la période. Entrée ouvre le pari." aria-valuemin="1" aria-valuemax={Math.max(points.length, 1)} aria-valuenow={survol ? points.indexOf(survol) + 1 : points.length} aria-valuetext={survol ? `${date(survol.o.jour)}, ${survol.o.joueur}` : 'dernier pari'} onpointerdown={poser} onpointermove={bouger} onpointerup={lever} onpointercancel={quitter} onpointerleave={quitter} onblur={quitter} onkeydown={clavier}>
    <defs><linearGradient id="{uid}g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="var(--couleur)" stop-opacity="0.26" /><stop offset="1" stop-color="var(--couleur)" stop-opacity="0" /></linearGradient></defs>
    {#if points.length && ligne}
      <g class="dessin">
        <path d="{ligne}L{W} {H - BAS}L0 {H - BAS}Z" fill="url(#{uid}g)" />
        <line class="zero" x1="0" x2={W} y1={Y(T.current.zero)} y2={Y(T.current.zero)} />
        {#if attendu}<g class="attendu"><path class="zone" d={zone} /><path class="tirets" d={trace(T.current.a)} /></g>{/if}
        <path class="trait" d={ligne} />
      </g>
      {#if geste?.souris && geste.d >= 6}<rect class="choix" x={Math.min(geste.a, geste.b)} width={Math.abs(geste.b - geste.a)} y="0" height={H - BAS} rx="10" />{/if}
      {#each mois as [mx, t], i (i)}<text x={mx} y={H - 6}>{t}</text>{/each}
      {#if la}<line class="fil" x1={la.x} x2={la.x} y1="0" y2={H - BAS} /><circle cx={la.x} cy={la.y} r="6" />{:else}<circle class="bout" cx={W} cy={Y(T.current.c[N - 1])} r="5" />{/if}
    {/if}
  </svg>
  {#if la}<p class={[survol.o.circuit]} style:left="{borner(la.x, 112, Math.max(112, W - 112))}px"><b>{survol.o.joueur}</b> {date(survol.o.jour)}</p>{/if}
</div>

<style>
  .cadre { position: relative; height: 100%; } svg { position: absolute; inset: 0; display: block; touch-action: pan-y; cursor: pointer; overflow: visible; outline-offset: 8px; border-radius: 12px; }
  .trait { fill: none; stroke: var(--couleur); stroke-width: 2.4; stroke-linecap: round; stroke-linejoin: round; } stop, .trait, circle { transition: stop-color 0.6s, stroke 0.6s, fill 0.6s; } .zero { stroke: rgb(255 255 255 / 0.13); stroke-dasharray: 2 5; } text { fill: var(--e3); font-size: 14px; }
  .dessin { animation: tirer 1.5s var(--souple) backwards; } @keyframes tirer { from { clip-path: inset(-20px 100% -20px 0); } to { clip-path: inset(-20px -20px -20px 0); } }
  .attendu { animation: poindre 0.7s ease 0.2s backwards; } @keyframes poindre { from { opacity: 0; } } .zone { fill: rgb(255 255 255 / 0.05); } .tirets { fill: none; stroke: var(--e2); stroke-width: 1.4; stroke-dasharray: 5 6; }
  circle { fill: var(--couleur); stroke: var(--fond); stroke-width: 3; } .bout { animation: poindre 0.5s ease 1.2s backwards; } .fil { stroke: rgb(255 255 255 / 0.25); } .choix { fill: rgb(255 255 255 / 0.08); }
  p { position: absolute; top: -34px; transform: translateX(-50%); white-space: nowrap; color: var(--e2); pointer-events: none; } p b { color: var(--encre); margin-right: 6px; }
</style>
