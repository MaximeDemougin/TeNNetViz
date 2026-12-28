<script>
  import { Tween } from 'svelte/motion';
  import { cubicOut } from 'svelte/easing';
  import { argent, jour, mois, nombre, teinte } from '../lib/format.js';
  import { adoucir, graduations } from '../lib/serie.js';

  // `autres` : les circuits, en traits fins derriere le total. `epure` : la
  // courbe et ses mois, sans les barres de chaque jour ni les surfaces.
  let { points, autres = [], circuit = null, surfaces, unites, survol = $bindable(null), choisirSurface, epure = false } = $props();
  let w = $state(1000), h = $state(440);
  const G = 4, HAUT = 22, N = 420;
  const BARRES = $derived(epure ? 0 : 44), PIED = $derived(epure ? 26 : 62);

  // A droite, la place d'ecrire le nom des circuits au bout de leur trait.
  const D = $derived(autres.length && w > 700 ? 86 : epure ? 12 : 30);
  const t0 = $derived(points[0].t), t1 = $derived(points.at(-1).t);
  const x = $derived((t) => (t1 > t0 ? G + ((t - t0) / (t1 - t0)) * (w - G - D) : (w - D) / 2));
  const tousLes = $derived([...points.flatMap((p) => [p.c, p.ca]), ...autres.flatMap((o) => o.points.map((p) => p.c))]);
  const bas = $derived(Math.min(0, ...tousLes));
  const haut = $derived.by(() => { const m = Math.max(0, ...tousLes); return m - bas < 1e-9 ? bas + 1 : m; });
  const sol = $derived(h - PIED - BARRES - 12);
  const part = $derived((v) => (haut - v) / (haut - bas));
  const y = $derived((v) => HAUT + part(v) * (sol - HAUT));

  // Changer de periode deforme la courbe au lieu de la remplacer : les deux ont
  // le meme nombre de points, en parts de la hauteur.
  function echantillon(cle) {
    const out = new Array(N); let k = 0;
    for (let i = 0; i < N; i++) {
      const t = t0 + (i / (N - 1)) * (t1 - t0);
      while (k < points.length - 2 && points[k + 1].t < t) k++;
      const a = points[k], b = points[Math.min(k + 1, points.length - 1)];
      out[i] = part(b.t > a.t ? a[cle] + ((b[cle] - a[cle]) * (t - a.t)) / (b.t - a.t) : a[cle]);
    }
    return out;
  }
  const entre = (a, b) => (u) => b.map((v, i) => a[i] + (v - a[i]) * u);
  const glisse = { duration: matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 620, easing: cubicOut, interpolate: entre };
  const cible = $derived({ c: echantillon('c'), ca: echantillon('ca') });
  const c = Tween.of(() => cible.c, glisse), ca = Tween.of(() => cible.ca, glisse);
  const chemin = (v) => v.map((p, i) => `${i ? 'L' : 'M'}${(G + (i / (N - 1)) * (w - G - D)).toFixed(1)} ${(HAUT + p * (sol - HAUT)).toFixed(1)}`).join('');
  // Au repos, le vrai trace : il passe par chaque jour, coins adoucis.
  const exact = (cle, pts = points) => adoucir(pts.map((p) => x(p.t)), pts.map((p) => y(p[cle])));
  const pose = $derived(c.current === cible.c);

  // Les noms au bout des traits, ecartes s'ils se touchent.
  const noms = $derived.by(() => {
    const l = autres.filter((o) => o.points.length > 1).map((o) => ({ nom: o.nom, y: y(o.points.at(-1).c) + 5 })).sort((a, b) => a.y - b.y);
    for (let k = 1; k < l.length; k++) l[k].y = Math.max(l[k].y, l[k - 1].y + 18);
    return l;
  });

  const i = $derived(survol ?? points.length - 1);
  const p = $derived(points[Math.min(i, points.length - 1)]);
  const reperes = $derived(epure ? [0] : graduations(bas, haut, h < 380 ? 3 : 4));

  const borne = $derived.by(() => { const g = points.map((q) => Math.abs(q.g)).sort((a, b) => a - b); return g[Math.floor(g.length * 0.95)] || g.at(-1) || 1; });
  const largeur = $derived(Math.max(1, Math.min(4, ((w - G - D) / Math.max(points.length, 1)) * 0.4)));
  const barre = $derived((q) => (q.veille ? 0 : Math.max(1, Math.min(1, Math.abs(q.g) / borne) * (BARRES / 2))));
  const milieu = $derived(h - PIED - BARRES / 2);

  const blocs = $derived(surfaces.map((s, k) => {
    // Une surface s'arrete la VEILLE de la suivante : ce jour-la compte deja pour l'autre.
    const suite = surfaces[k + 1] && Date.parse(surfaces[k + 1].debut);
    return { ...s, a: Date.parse(s.debut), b: suite ?? t1, dernier: suite ? new Date(suite - 864e5).toISOString().slice(0, 10) : null };
  })
    .filter((s) => s.b > t0 && s.a <= t1).map((s) => ({ ...s, x0: x(Math.max(s.a, t0)), x1: x(Math.min(s.b, t1)) })));

  const dates = $derived.by(() => {
    const jours = (t1 - t0) / 864e5, out = [];
    if (jours > 50) {
      const pas = w < 560 ? 3 : 1, d = new Date(points[1]?.t ?? t0);
      for (let m = new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), 1)); m.getTime() <= t1; m = new Date(Date.UTC(m.getUTCFullYear(), m.getUTCMonth() + pas, 1)))
        out.push({ x: Math.max(x(m.getTime()), G), nom: mois(m) });
    } else {
      const pas = Math.max(1, Math.ceil(jours / (w < 560 ? 3 : 7)));
      for (let t = points[1]?.t ?? t0; t <= t1; t += pas * 864e5) out.push({ x: x(t), nom: jour(new Date(t)) });
    }
    return out.filter((d, k) => d.x < w - 40 && (k === 0 || d.x - out[k - 1].x > 34));
  });

  function viser(e) {
    const r = e.currentTarget.getBoundingClientRect(), t = t0 + ((e.clientX - r.left - G) / (w - G - D)) * (t1 - t0);
    let a = 1, b = points.length - 1;
    while (b - a > 1) { const m = (a + b) >> 1; if (points[m].t < t) a = m; else b = m; }
    survol = t - points[a].t < points[b].t - t ? a : b;
  }
  function clavier(e) {
    const pas = { ArrowLeft: -1, ArrowRight: 1, PageUp: 7, PageDown: -7 }[e.key];
    if (e.key === 'Escape') { survol = null; return; }
    if (e.key === 'Home') survol = 1; else if (e.key === 'End') survol = points.length - 1;
    else if (pas) survol = Math.max(1, Math.min(points.length - 1, i + pas)); else return;
    e.preventDefault();
  }
</script>

<div class="courbe" data-circuit={circuit} bind:clientWidth={w} bind:clientHeight={h}>
  <svg width={w} height={h} role="slider" tabindex="0" aria-label="Parcourir les gains jour par jour" aria-valuemin="1" aria-valuemax={points.length - 1} aria-valuenow={i}
    aria-valuetext="{jour(new Date(p.t))} : {argent(p.c, unites, true)}, attendu {argent(p.ca, unites, true)}"
    onpointermove={viser} onpointerdown={viser} onpointerleave={() => (survol = null)} onkeydown={clavier} onblur={() => (survol = null)}>
    {#each reperes as r (r)}
      <line class={['repere', { zero: r === 0 }]} x1="0" x2={w} y1={y(r)} y2={y(r)} />
      <text class="echelle" x={r === 0 ? w : 2} y={y(r) + (r === 0 ? 17 : -6)} text-anchor={r === 0 ? 'end' : 'start'}>{nombre(r)}{'\u00a0'}{unites ? 'u' : '€'}</text>
    {/each}
    <g class="traces">
      {#each autres as o (o.nom)}<path class="autre" data-circuit={o.nom} d={exact('c', o.points)} />{/each}
      <path class="attendu" d={pose ? exact('ca') : chemin(ca.current)} />
      <path class="gains" d={pose ? exact('c') : chemin(c.current)} />
      {#if !epure}{#each points as q, k (q.j)}
        <rect rx={Math.min(largeur / 2, 3)} class={[q.g >= 0 ? 'plus' : 'moins', { vise: k === survol }]} x={x(q.t) - largeur / 2} width={largeur} y={q.g >= 0 ? milieu - barre(q) : milieu} height={barre(q)} />
      {/each}{/if}
    </g>
    {#if !epure}<line class="axe" x1="0" x2={w - D} y1={milieu} y2={milieu} />{/if}
    {#if points.length > 6}<text class="nom" x={w - D - 2} y={y(points.at(-1).ca) + (points.at(-1).ca >= points.at(-1).c ? -13 : 24)} text-anchor="end">attendu</text>{/if}
    {#if survol !== null}<line class="viseur" x1={x(p.t)} x2={x(p.t)} y1={HAUT - 14} y2={h - PIED} /><circle class="noeud" cx={x(p.t)} cy={y(p.ca)} r="3.5" />{/if}
    <circle class="bout" r="5" cx={survol === null ? w - D : x(p.t)} cy={survol === null ? HAUT + c.current[N - 1] * (sol - HAUT) : y(p.c)} />
    {#if D > 60}{#each noms as o (o.nom)}<text class="bout-nom" data-circuit={o.nom} x={w - D + 12} y={o.y}>{o.nom}</text>{/each}{/if}
    {#each dates as d (d.nom + d.x)}<text class="date" x={d.x} y={h - 4}>{d.nom}</text>{/each}
  </svg>
  {#if !epure}<div class="ruban">
    {#each blocs as b, k (b.debut)}
      <button type="button" style:left="{b.x0}px" style:width="{b.x1 - b.x0 - (k < blocs.length - 1 ? 3 : 0)}px" style:--surface={teinte(b.s)}
        aria-label="Voir seulement : {b.s.toLowerCase()}, du {jour(new Date(b.a))} au {jour(new Date(b.b))}" onclick={() => choisirSurface(b)}>{#if b.x1 - b.x0 > b.s.length * 8 + 20}{b.s.toLowerCase()}{/if}</button>
    {/each}
  </div>{/if}
</div>

<style>
  .courbe { position: relative; height: 100%; min-height: 300px; }
  svg { display: block; position: absolute; inset: 0; touch-action: pan-y; cursor: crosshair; outline-offset: 6px; border-radius: 4px; }
  .repere { stroke: var(--trait); stroke-width: 1; opacity: 0.55; }
  .zero { opacity: 1; stroke: var(--neutre); }
  text { font: 400 14px/1 var(--texte); fill: var(--encre2); }
  .echelle { fill: var(--encre3); }
  .nom { fill: var(--encre2); }
  .courbe { --trait-courbe: var(--vert); } .courbe[data-circuit='ATP'], .courbe[data-circuit='WTA'], .courbe[data-circuit='Doubles'] { --trait-courbe: var(--teinte); }
  .gains { fill: none; stroke: var(--trait-courbe); stroke-width: 2; stroke-linejoin: round; stroke-linecap: round; }
  .attendu { fill: none; stroke: var(--encre2); stroke-width: 1.25; stroke-dasharray: 1 5; stroke-linecap: round; }
  .plus { fill: var(--encre2); } .moins { fill: var(--perte); }
  rect { opacity: 0.72; } .vise { opacity: 1; stroke: var(--encre); stroke-width: 1; paint-order: stroke; }
  .axe { stroke: var(--neutre); }
  .viseur { stroke: var(--encre); stroke-width: 1; }
  .noeud { fill: var(--plan); stroke: var(--encre2); stroke-width: 1.5; }
  .autre { fill: none; stroke: var(--teinte); stroke-width: 1.25; stroke-linecap: round; } .bout-nom { fill: var(--teinte); font-weight: 500; }
  .bout { fill: var(--trait-courbe); stroke: var(--plan); stroke-width: 2; }
  @media (max-width: 720px) { .gains { stroke-width: 1.5; } .autre { stroke-width: 1; } }
  .traces { animation: tracer 1.3s cubic-bezier(0.4, 0, 0.1, 1) backwards; }
  @keyframes tracer { from { clip-path: inset(0 100% 0 0); } to { clip-path: inset(0 0 0 0); } }
  .ruban { position: absolute; left: 0; right: 0; bottom: 28px; height: 26px; }
  /* Un filet de couleur, son nom dessous ; toute la hauteur repond au doigt. */
  .ruban button { position: absolute; top: 0; height: 26px; min-width: 4px; padding: 7px 0 0; border: 0; background: linear-gradient(var(--surface), var(--surface)) top / 100% 2px no-repeat; color: var(--encre2); font-size: 14px; text-align: left; line-height: 18px; overflow: hidden; white-space: nowrap; transition: color 0.2s; }
  .ruban button:hover { color: var(--encre); background-size: 100% 3px; }
</style>
