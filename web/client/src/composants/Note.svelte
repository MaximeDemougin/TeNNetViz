<script>
  // Un pourcentage qui se lit a sa couleur : violet, tres fort ; vert, bon ;
  // jaune, maigre ; rouge, perdant. Gris : trop peu de paris pour juger.
  import { pourcent } from '../lib/format.js';
  let { v, vert = 5, peu = false, d = 1 } = $props();
  const n = $derived(v >= 10 ? 'var(--violet)' : v >= vert ? 'var(--vert)' : v >= 0 ? '#f5c451' : 'var(--rouge)');
</script>

{#if v === null || v === undefined}<span class="vide">—</span>{:else}<span class={{ peu }} style:--n={n} title={peu ? 'Trop peu de paris pour juger' : undefined}>{pourcent(v, d)}</span>{/if}

<style> span { display: inline-block; min-width: 54px; text-align: center; border-radius: 7px; padding: 3px 7px; font-weight: 700; font-size: 14px; line-height: 1.3; color: #0c0e12; background: var(--n); white-space: nowrap; } .peu { background: var(--leve); color: var(--e2); font-weight: 600; } .vide { background: none; color: var(--e3); } </style>
