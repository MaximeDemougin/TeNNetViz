<script>
  // Le ROI obtenu, en barres ; l'attendu, en points relies. Une barre pale ne
  // repose que sur peu de paris.
  import { survol } from '../lib/bulle.svelte.js';
  import { MATCHS_MIN } from '../lib/calculs.js';
  import { nombre, pourcent, ton } from '../lib/format.js';
  let { groupes, nom } = $props();
  let W = $state(0);
  const H = 300, G = 52, D = 14, HAUT = 26, BAS = 34;
  const V = $derived(groupes.flatMap((g) => [g.roi, g.roiAttendu]).filter((v) => v !== null)), hi = $derived(Math.max(5, ...V) * 1.08), lo = $derived(Math.min(0, ...V) - (Math.min(0, ...V) < 0 ? hi * 0.12 : 0)), Y = $derived((v) => HAUT + ((hi - v) / (hi - lo)) * (H - HAUT - BAS)), l = $derived((W - G - D) / Math.max(groupes.length, 1)), X = $derived((i) => G + (i + 0.5) * l);
  const pas = $derived([1, 2, 5, 10, 20, 50, 100].find((p) => (hi - lo) / p <= 6) ?? 200), reperes = $derived(Array.from({ length: 20 }, (_, i) => (Math.ceil(lo / pas) + i) * pas).filter((v) => v <= hi));
</script>

<div bind:clientWidth={W}>{#if W}<svg width={W} height={H} role="img" aria-label={nom}>
  {#each reperes as v (v)}<line x1={G} x2={W - D} y1={Y(v)} y2={Y(v)} class={{ zero: !v }} /><text x={G - 9} y={Y(v) + 4} text-anchor="end">{nombre(v)} %</text>{/each}
  {#each groupes as g, i (g.nom)}<rect class={{ moins: g.roi < 0, peu: g.paris < MATCHS_MIN }} x={X(i) - Math.min(34, l * 0.32)} width={Math.min(68, l * 0.64)} y={Y(Math.max(0, g.roi))} height={Math.max(1.5, Math.abs(Y(g.roi) - Y(0)))} rx="7" {@attach survol(() => ({ titre: g.nom, lignes: [['ROI', pourcent(g.roi), ton(g.roi)], ['Attendu', pourcent(g.roiAttendu)], ['Paris', nombre(g.paris)]] }))} /><text class="v" x={X(i)} y={g.roi >= 0 ? Y(g.roi) - 7 : Y(g.roi) + 17} text-anchor="middle">{pourcent(g.roi, l < 60 ? 0 : 1)}</text><text class="n" x={X(i)} y={H - 8} text-anchor="middle">{l < 90 ? g.nom.replace(' à ', '-').replace('moins de ', '<').replace(' et plus', '+') : g.nom}</text>{/each}
  <path d={groupes.map((g, i) => `${i ? 'L' : 'M'}${X(i)} ${Y(g.roiAttendu)}`).join('')} />{#each groupes as g, i (g.nom)}<circle cx={X(i)} cy={Y(g.roiAttendu)} r="4.500" />{/each}
</svg>{/if}</div>

<style> svg { display: block; } line { stroke: var(--grille); } .zero { stroke: var(--zero); } text { font-size: 15px; font-weight: 400; fill: var(--e3); } .v { fill: var(--encre); font-weight: 600; } .n { fill: var(--e2); } rect { fill: var(--vert); opacity: 0.75; transition: opacity 0.2s, y 0.5s var(--souple), height 0.5s var(--souple); } .moins { fill: var(--rouge); } .peu { opacity: 0.3; } rect:hover { opacity: 1; } path { fill: none; stroke: var(--bleu); stroke-width: 1.8; stroke-dasharray: 5 5; } circle { fill: var(--bleu); stroke: var(--carte); stroke-width: 2; } </style>
