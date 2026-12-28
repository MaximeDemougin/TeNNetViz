<script>
  import { regrouper } from '../lib/calculs.js';
  import { argent } from '../lib/etat.svelte.js';
  import { nombre, NBSP } from '../lib/format.js';
  let { paris } = $props();
  const G = $derived(regrouper(paris, 'Compétition')), total = $derived(G.reduce((a, g) => a + g.mise, 0) || 1);
</script>

<div class="ct"><h2>Répartition des mises</h2>
  {#if G.length}<div class="rep" aria-hidden="true">{#each G as g (g.nom)}<u class={g.nom} style:width="{(g.mise / total) * 100}%"></u>{/each}</div>
    <div class="leg">{#each G as g (g.nom)}<p class={g.nom}>{g.nom}<span>{argent(g.mise, false, 0)}</span><b>{nombre((g.mise / total) * 100)}{NBSP}%</b></p>{/each}</div>{:else}<p class="vide">Aucune mise.</p>{/if}
</div>

<style>
  .ct { padding: 14px 18px; } h2 { font-size: 16px; margin-bottom: 10px; } .rep { display: flex; height: 22px; border-radius: 7px; overflow: hidden; gap: 2px; margin: 2px 0 11px; } u { background: var(--c); transition: width 0.6s var(--souple); } .leg { display: grid; gap: 5px; } .leg p { display: flex; align-items: center; gap: 8px; font-weight: 600; } .leg p::before { content: ''; width: 9px; height: 9px; border-radius: 50%; background: var(--c); } .leg span { margin-left: auto; color: var(--e2); font-weight: 500; } .leg b { width: 46px; text-align: right; }
</style>
