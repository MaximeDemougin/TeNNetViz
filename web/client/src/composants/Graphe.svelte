<script>
  // Un graphe simple, en SVG : des lignes, une zone, des points avec leur
  // fourchette. Sert aux baisses, aux saisons, a la projection, aux cotes.
  import { borner } from '../lib/format.js';
  let { series = [], zone = null, points = [], reperesX = [], ecrireY, reperesY = null, log = false, hauteur = 260, lire = null, nom, y0 = null, y1 = null, diagonale = false } = $props();
  let W = $state(600), vise = $state.raw(null);
  const HAUT = 12, BAS = 28, D = 12, f = (v) => (log ? Math.log(v) : v);
  const tous = $derived([...series.flatMap((s) => s.points), ...(zone ?? []).flatMap(([x, a, b]) => [[x, a], [x, b]]), ...points.flatMap((p) => [[p.x, p.bas], [p.x, p.haut]])]);
  const bx = $derived([Math.min(...tous.map((p) => p[0])), Math.max(...tous.map((p) => p[0]))]);
  const by = $derived([y0 ?? Math.min(...tous.map((p) => p[1])), y1 ?? Math.max(...tous.map((p) => p[1]))].map(f));
  const gradues = $derived.by(() => {
    const a = log ? Math.exp(by[0]) : by[0], b = log ? Math.exp(by[1]) : by[1];
    if (reperesY) return reperesY.filter((v) => v >= a && v <= b);
    const e = (b - a) / 4 || 1, p = 10 ** Math.floor(Math.log10(e)), pas = [1, 2, 5, 10].map((k) => k * p).find((q) => (b - a) / q <= 5) ?? e, out = [];
    for (let k = Math.ceil(a / pas - 1e-9); k * pas <= b + 1e-9; k++) out.push(k * pas);
    return out;
  });
  const G = $derived(16 + 7.4 * Math.max(3, ...gradues.map((v) => ecrireY(v).length)));
  const X = $derived((x) => G + ((x - bx[0]) / (bx[1] - bx[0] || 1)) * (W - G - D)), Y = $derived((y) => HAUT + ((by[1] - f(y)) / (by[1] - by[0] || 1)) * (hauteur - HAUT - BAS));
  // Une etiquette sur deux, sur trois : tant qu'elles se touchent.
  const lisibles = $derived.by(() => { const v = reperesX.filter(([x]) => x >= bx[0] - (bx[1] - bx[0]) * 0.02 && x <= bx[1]), n = Math.max(1, Math.ceil((v.length * 56) / Math.max(1, W - G - D))); return v.filter((_, i) => i % n === 0); });
  /** Sur une echelle de cotes, les petites se tassent : on n'ecrit pas deux reperes l'un sur l'autre. */
  const visibles = $derived.by(() => { let bas = Infinity; return gradues.filter((v) => { const y = Y(v); if (Math.abs(bas - y) < 17) return false; bas = y; return true; }); });
  const trace = (p, escalier) => p.map(([x, y], i) => (i ? (escalier ? `H${X(x).toFixed(1)}V${Y(y).toFixed(1)}` : `L${X(x).toFixed(1)} ${Y(y).toFixed(1)}`) : `M${X(x).toFixed(1)} ${Y(y).toFixed(1)}`)).join('');
  function viser(e) { if (!lire) return; const r = e.currentTarget.getBoundingClientRect(), x = bx[0] + borner((e.clientX - r.left - G) / (W - G - D), 0, 1) * (bx[1] - bx[0]), t = lire(x); vise = t && { x: X(t.x), texte: t.texte }; }
</script>

<div class="g" style:height="{hauteur}px" bind:clientWidth={W}>
  {#if tous.length}
    <svg width={W} height={hauteur} role="img" aria-label={nom} onpointermove={viser} onpointerdown={viser} onpointerleave={() => (vise = null)}>
      {#each visibles as v (v)}<line class={{ zero: Math.abs(v) < 1e-9 }} x1={G} x2={W - D} y1={Y(v)} y2={Y(v)} /><text x={G - 8} y={Y(v) + 5} text-anchor="end">{ecrireY(v)}</text>{/each}
      {#each lisibles as [v, t], i (i)}<text x={borner(X(v), G + 14, W - 22)} y={hauteur - 7} text-anchor="middle">{t}</text>{/each}
      {#if zone}<path class="zone" d="{trace(zone.map(([x, a]) => [x, a]))}{trace([...zone].reverse().map(([x, , b]) => [x, b])).replace('M', 'L')}Z" />{/if}
      {#if diagonale}<line class="diag" x1={X(Math.max(bx[0], by[0]))} y1={Y(Math.max(bx[0], by[0]))} x2={X(Math.min(bx[1], by[1]))} y2={Y(Math.min(bx[1], by[1]))} />{/if}
      {#each series as s (s.nom)}{#if s.points.length > 1}{#if s.aire}<path d="{trace(s.points)}L{X(s.points.at(-1)[0])} {Y(0)}L{X(s.points[0][0])} {Y(0)}Z" fill={s.couleur} opacity="0.16" />{/if}<path class="s" d={trace(s.points, s.escalier)} stroke={s.couleur} stroke-width={s.large ?? 2} stroke-dasharray={s.tirets} />{/if}{/each}
      {#each points as p, i (i)}<line class="fo" x1={X(p.x)} x2={X(p.x)} y1={Y(p.haut)} y2={Y(p.bas)} /><circle cx={X(p.x)} cy={Y(p.y)} r="5"><title>{p.titre}</title></circle>{/each}
      {#if vise}<line class="vise" x1={vise.x} x2={vise.x} y1={HAUT} y2={hauteur - BAS} />{/if}
    </svg>
    {#if vise}<p class="bulle" style:left="{borner(vise.x, 95, Math.max(95, W - 95))}px">{vise.texte}</p>{/if}
  {/if}
</div>

<style>
  .g { position: relative; } svg { display: block; position: absolute; inset: 0; touch-action: pan-y; } text { fill: var(--e2); font-size: 14px; } line { stroke: rgb(255 255 255 / 0.08); } .zero { stroke: rgb(255 255 255 / 0.26); }
  .s { fill: none; stroke-linejoin: round; } .zone { fill: rgb(60 201 167 / 0.13); } .diag { stroke: var(--encre); stroke-dasharray: 6 6; stroke-width: 1.2; } .fo { stroke: var(--vert); stroke-width: 2; opacity: 0.55; } circle { fill: var(--vert); stroke: var(--fond); stroke-width: 1.5; } .vise { stroke: rgb(255 255 255 / 0.4); }
  .bulle { position: absolute; top: 0; transform: translateX(-50%); background: var(--encre); color: #14151a; border-radius: 99px; padding: 5px 14px; font-size: 15px; white-space: nowrap; pointer-events: none; }
</style>
