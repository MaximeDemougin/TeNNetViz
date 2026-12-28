<script>
  // Un graphe simple, en SVG : des lignes, une zone, des points avec leur
  // fourchette. Sert aux baisses, aux saisons, a la projection, aux cotes.
  import { bulle, cacher, montrer, survol } from '../lib/bulle.svelte.js';
  import { borner } from '../lib/format.js';
  let { series = [], zone = null, points = [], reperesX = [], ecrireY, reperesY = null, log = false, hauteur = 260, lire = null, nom, y0 = null, y1 = null, diagonale = false } = $props();
  const uid = $props.id();
  let W = $state(600), vise = $state.raw(null);
  const HAUT = 12, BAS = 28, D = 12, f = (v) => (log ? Math.log(v) : v);
  const tous = $derived([...series.flatMap((s) => s.points), ...(zone ?? []).flatMap(([x, a, b]) => [[x, a], [x, b]]), ...points.flatMap((p) => [[p.x, p.bas], [p.x, p.haut]])]);
  const bx = $derived([Math.min(...tous.map((p) => p[0])), Math.max(...tous.map((p) => p[0]))]);
  const by = $derived([y0 ?? Math.min(...tous.map((p) => p[1])), y1 ?? Math.max(...tous.map((p) => p[1]))].map(f));
  const gradues = $derived.by(() => {
    const a = log ? Math.exp(by[0]) : by[0], b = log ? Math.exp(by[1]) : by[1];
    if (reperesY) return reperesY.filter((v) => v >= a && v <= b);
    const e = (b - a) / 3 || 1, p = 10 ** Math.floor(Math.log10(e)), pas = [1, 2, 2.5, 5, 10].map((k) => k * p).find((q) => (b - a) / q <= 4) ?? e, out = [];
    for (let k = Math.ceil(a / pas - 1e-9); k * pas <= b + 1e-9; k++) out.push(k * pas);
    return out;
  });
  const G = $derived(18 + 8.2 * Math.max(3, ...gradues.map((v) => ecrireY(v).length)));
  const X = $derived((x) => G + ((x - bx[0]) / (bx[1] - bx[0] || 1)) * (W - G - D)), Y = $derived((y) => HAUT + ((by[1] - f(y)) / (by[1] - by[0] || 1)) * (hauteur - HAUT - BAS));
  // Une etiquette sur deux, sur trois : tant qu'elles se touchent.
  const lisibles = $derived.by(() => { const v = reperesX.filter(([x]) => x >= bx[0] - (bx[1] - bx[0]) * 0.02 && x <= bx[1]), n = Math.max(1, Math.ceil((v.length * 60) / Math.max(1, W - G - D))); return v.filter((_, i) => i % n === 0); });
  /** Sur une echelle de cotes, les petites se tassent : on n'ecrit pas deux reperes l'un sur l'autre. */
  const visibles = $derived.by(() => { let bas = Infinity; return gradues.filter((v) => { const y = Y(v); if (Math.abs(bas - y) < 17) return false; bas = y; return true; }); });
  const peindre = (s) => (s.couleur === 'signe' ? `url(#${uid}s)` : s.couleur);
  const trace = (p, escalier) => p.map(([x, y], i) => (i ? (escalier ? `H${X(x).toFixed(1)}V${Y(y).toFixed(1)}` : `L${X(x).toFixed(1)} ${Y(y).toFixed(1)}`) : `M${X(x).toFixed(1)} ${Y(y).toFixed(1)}`)).join('');
  function viser(e) {
    if (!lire) return;
    const r = e.currentTarget.getBoundingClientRect(), x = bx[0] + borner((e.clientX - r.left - G) / (W - G - D), 0, 1) * (bx[1] - bx[0]), t = lire(x);
    // Le point le plus proche de la premiere courbe : on voit ce que la bulle lit.
    const p = t && series.at(-1)?.points.reduce((m, q) => (Math.abs(q[0] - t.x) < Math.abs(m[0] - t.x) ? q : m));
    vise = t && { x: X(t.x), y: p ? Y(p[1]) : null, texte: t.texte };
    const [titre, ...reste] = t?.texte.split(' : ') ?? []; if (e.pointerType === 'mouse' && t) montrer(e.currentTarget, { titre, sous: reste.join(' : ') }, e);
  }
</script>

<div class="g" style:height="{hauteur}px" bind:clientWidth={W}>
  {#if tous.length}
    <svg data-geste width={W} height={hauteur} role="img" aria-label={nom} onpointermove={viser} onpointerdown={viser} onpointerleave={(e) => { vise = null; cacher(e.currentTarget); }}>
      {#each visibles as v (v)}<line class={{ zero: Math.abs(v) < 1e-9 }} x1={G} x2={W - D} y1={Y(v)} y2={Y(v)} /><text x={G - 8} y={Y(v) + 5} text-anchor="end">{ecrireY(v)}</text>{/each}
      {#each lisibles as [v, t], i (i)}<text x={borner(X(v), G + 14, W - 22)} y={hauteur - 7} text-anchor="middle">{t}</text>{/each}
      <defs><linearGradient id="{uid}s" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="0" y2={hauteur}>{#each [['vert', 0], ['vert', 1], ['rouge', 1], ['rouge', 2]] as [c, k], i (i)}<stop offset={k === 0 ? 0 : k === 2 ? 1 : borner(Y(0) / hauteur, 0, 1)} stop-color="var(--{c})" />{/each}</linearGradient></defs>
      {#if zone}<path class="zone" d="{trace(zone.map(([x, a]) => [x, a]))}{trace([...zone].reverse().map(([x, , b]) => [x, b])).replace('M', 'L')}Z" />{/if}
      {#if diagonale}<line class="diag" x1={X(Math.max(bx[0], by[0]))} y1={Y(Math.max(bx[0], by[0]))} x2={X(Math.min(bx[1], by[1]))} y2={Y(Math.min(bx[1], by[1]))} />{/if}
      {#each series as s (s.nom)}{#if s.points.length > 1}{#if s.aire}<path d="{trace(s.points)}L{X(s.points.at(-1)[0])} {Y(0)}L{X(s.points[0][0])} {Y(0)}Z" fill={peindre(s)} opacity="0.17" />{/if}<path class="s" d={trace(s.points, s.escalier)} stroke={peindre(s)} stroke-width={s.large ?? 2} stroke-dasharray={s.tirets} />{/if}{/each}
      {#each points as p, i (i)}<line class="fo" x1={X(p.x)} x2={X(p.x)} y1={Y(p.haut)} y2={Y(p.bas)} /><circle class="pt" cx={X(p.x)} cy={Y(p.y)} r="7" {@attach survol(() => ({ titre: '', lignes: p.titre }))} />{/each}
      {#if vise}<line class="vise" x1={vise.x} x2={vise.x} y1={HAUT} y2={hauteur - BAS} />{#if vise.y !== null}<circle class="doigt" cx={vise.x} cy={vise.y} r="6" />{/if}{/if}
    </svg>
    {#if vise && !bulle.dit}<p class="bulle" style:left="{borner(vise.x, 95, Math.max(95, W - 95))}px">{vise.texte}</p>{/if}
  {/if}
</div>

<style>
  .g { position: relative; } svg { display: block; position: absolute; inset: 0; touch-action: pan-y; } text { fill: var(--e3); font-size: 15px; font-weight: 400; } line { stroke: var(--grille); } .zero { stroke: var(--zero); }
  .s { fill: none; stroke-linejoin: round; } .zone { fill: color-mix(in srgb, var(--bleu) 15%, transparent); } .diag { stroke: var(--bleu-clair); stroke-dasharray: 6 6; stroke-width: 1.2; } .fo { stroke: var(--e3); stroke-width: 2; } circle { fill: var(--encre); stroke: var(--fond); stroke-width: 3; transition: transform 0.3s var(--souple); transform-box: fill-box; transform-origin: center; } .pt:hover { transform: scale(1.5); } .doigt { fill: var(--encre); pointer-events: none; } .vise { stroke: var(--voile3); }
  .bulle { position: absolute; top: 0; transform: translateX(-50%); background: var(--encre); color: var(--carte); border-radius: 99px; padding: 5px 14px; white-space: nowrap; pointer-events: none; }
</style>
