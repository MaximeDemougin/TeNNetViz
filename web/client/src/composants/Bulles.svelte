<script>
  // Un rond par joueur : a droite, ceux qu'on a beaucoup joues. Entre les deux
  // courbes, le hasard suffit a expliquer le ROI.
  import { Z90 } from '../lib/calculs.js';
  import { argent } from '../lib/etat.svelte.js';
  import { borner, nombre, pluriel, pourcent } from '../lib/format.js';
  let { joueurs, paris, choisi = null, choisir } = $props();
  let W = $state(0), vise = $state.raw(null);
  const H = 330, G = 54, D = 18, HAUT = 14, BAS = 36, MINI = 3;
  const J = $derived(joueurs.filter((j) => j.paris >= MINI && j.mise > 0)), xmax = $derived(Math.max(...J.map((j) => j.paris), MINI + 3) + 0.7), gros = $derived(Math.max(...J.map((j) => j.mise), 1));
  // Ce que le ROI d'UN pari bouge : de la, l'entonnoir du hasard.
  const base = $derived.by(() => { const r = paris.filter((o) => o.mise > 0).map((o) => (o.gain / o.mise) * 100), m = r.reduce((a, b) => a + b, 0) / (r.length || 1); return { m, s: Math.sqrt(r.reduce((a, b) => a + (b - m) ** 2, 0) / Math.max(1, r.length - 1)) }; });
  const HI = 200, LO = -110, X = (n) => G + ((n - MINI + 0.7) / (xmax - MINI + 0.7)) * (W - G - D), Y = (v) => HAUT + ((HI - borner(v, LO, HI)) / (HI - LO)) * (H - HAUT - BAS), R = (j) => 5 + Math.sqrt(j.mise / gros) * 13;
  const bord = (k) => Array.from({ length: 40 }, (_, i) => { const n = MINI - 0.5 + (i / 39) * (xmax - MINI + 0.5); return `${i ? 'L' : 'M'}${X(n).toFixed(1)} ${Y(base.m + (k * Z90 * base.s) / Math.sqrt(n)).toFixed(1)}`; }).join('');
  const pas = $derived(xmax > 30 ? 10 : xmax > 14 ? 4 : 2);
</script>

<div bind:clientWidth={W}>
  {#if W && J.length}<svg width={W} height={H} role="group" aria-label="Le ROI de chaque joueur selon le nombre de paris">
      {#each [-100, 0, 100, 200] as v (v)}<line x1={G} x2={W - D} y1={Y(v)} y2={Y(v)} class={{ zero: !v }} /><text x={G - 9} y={Y(v) + 4} text-anchor="end">{nombre(v)} %</text>{/each}
      {#each Array.from({ length: Math.floor(xmax / pas) }, (_, i) => (i + 1) * pas).filter((n) => n >= MINI) as n (n)}<text x={X(n)} y={H - 14} text-anchor="middle">{n}</text>{/each}
      <path class="ent" d="{bord(1)}{bord(-1).split(/(?=[ML])/).reverse().join('').replace('M', 'L').replace(/^L/, 'L')}Z" /><path class="b" d={bord(1)} /><path class="b" d={bord(-1)} />
      {#each J as j (j.nom)}<circle class={{ moins: j.roi < 0, la: j.nom === choisi }} cx={X(j.paris)} cy={Y(j.roi)} r={R(j)} role="presentation" onclick={() => choisir(j)} onpointerenter={() => (vise = j)} onpointerleave={() => (vise = null)} />{/each}</svg>
    {#if vise}<p style:left="{borner(X(vise.paris), 130, W - 130)}px" style:top="{Math.max(0, Y(vise.roi) - R(vise) - 40)}px"><b>{vise.nom}</b> {pluriel(vise.paris, 'pari')}, ROI {pourcent(vise.roi, 0)}, <b class={vise.gain < 0 ? 'r' : 'v'}>{argent(vise.gain)}</b></p>{/if}
  {:else}<p class="vide">Pas encore de joueur avec {MINI} paris.</p>{/if}
</div>

<style>
  div { position: relative; min-height: 80px; } svg { display: block; } line { stroke: #242833; } .zero { stroke: #3a404d; } text { font-size: 13px; font-weight: 500; fill: var(--e3); } .ent { fill: rgb(255 255 255 / 0.035); } .b { fill: none; stroke: #59606e; stroke-dasharray: 5 5; } circle { fill: rgb(46 189 150 / 0.4); stroke: var(--vert); cursor: pointer; transition: fill 0.2s; } .moins { fill: rgb(240 96 95 / 0.36); stroke: var(--rouge); } circle:hover { filter: brightness(1.4); } .la { stroke: #fff; stroke-width: 2.5; } p:not(.vide) { position: absolute; transform: translateX(-50%); white-space: nowrap; background: var(--leve2); border-radius: 99px; padding: 5px 14px; font-size: 14px; color: var(--e2); pointer-events: none; box-shadow: 0 6px 20px rgb(0 0 0 / 0.4); } p b:first-child { color: var(--encre); } .vide { padding: 14px 18px; }
</style>
