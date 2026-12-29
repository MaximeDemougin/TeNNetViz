<script>
  // Combien de fois on a gagne, ou perdu, tant de paris de suite.
  import Emo from './Emo.svelte';
  import { survol } from '../lib/bulle.svelte.js';
  import { suites } from '../lib/calculs.js';
  let { paris } = $props();
  const S = $derived(suites(paris));
  const longueurs = $derived.by(() => { const m = Math.max(...S.map((s) => s.longueur), 1); return Array.from({ length: m }, (_, i) => ({ n: i + 1, g: S.filter((s) => s.gagnee && s.longueur === i + 1).length, p: S.filter((s) => !s.gagnee && s.longueur === i + 1).length })).filter((l) => l.g || l.p); }), plus = $derived(Math.max(...longueurs.flatMap((l) => [l.g, l.p]), 1));
</script>

<div class="ct"><header><h2><Emo de="Longueur des séries" />Longueur des séries</h2><p class="lg"><i class="v1"></i>gagnées<i class="r1"></i>perdues</p></header><div class="dans tab">{#each longueurs as l (l.n)}<p class="se" {@attach survol(() => ({ titre: `${l.n} de suite`, lignes: [['Gagnés', `${l.g} fois`, 'v'], ['Perdus', `${l.p} fois`, 'r']] }), null, null, 'dessus')}><b>{l.n}</b><span><i style:width="{(l.g / plus) * 100}%"></i></span><span><i class="p1" style:width="{(l.p / plus) * 100}%"></i></span></p>{/each}</div></div>

<style>
  .lg { display: flex; align-items: center; gap: 8px; color: var(--e2); } .lg i { width: 12px; height: 12px; border-radius: 5px; } .v1 { background: var(--vert); } .r1 { background: var(--rouge); margin-left: 8px; }
  .se { display: grid; grid-template-columns: 24px 1fr 1fr; gap: 16px; align-items: center; height: 32px; margin: 0 -12px; padding: 0 12px; border-radius: 9px; transition: background 0.2s; } .se:hover { background: var(--survol); } .se b { text-align: right; font-weight: 400; color: var(--e2); } .se i { display: block; min-width: 0; height: 14px; border-radius: 5px; background: var(--vert); opacity: 0.7; transition: opacity 0.2s, width 0.6s var(--souple); } .se:hover i { opacity: 1; } .se .p1 { background: var(--rouge); }
</style>
