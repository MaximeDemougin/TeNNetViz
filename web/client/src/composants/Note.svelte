<script>
  // Un pourcentage qui se lit a sa couleur, sans crier : violet, tres fort ; vert,
  // bon ; jaune, maigre ; rouge, perdant. Gris : trop peu de paris pour juger, ou `offre` sans interet.
  import { pourcent } from '../lib/format.js';
  let { v, vert = 5, peu = false, offre = false, d = 1 } = $props();
  const n = $derived(v >= 10 ? 'var(--violet)' : v >= vert ? 'var(--vert)' : v >= 0 ? '#f5c451' : '#ff8785');
</script>

{#if v === null || v === undefined}<span class="vide">—</span>{:else}<span class={{ peu: peu || (offre && v < 0) }} style:--n={n}>{pourcent(v, d)}</span>{/if}

<style> span { display: inline-block; min-width: 66px; text-align: center; border-radius: 9px; padding: 4px 9px; font-weight: 600; line-height: 1.3; color: var(--n); background: color-mix(in srgb, var(--n) 15%, transparent); white-space: nowrap; transition: background 0.2s, color 0.2s; } :global(tr.clic:hover) span:not(.peu, .vide) { background: var(--n); color: #0c0e12; } .peu { background: none; color: var(--e3); font-weight: 400; } .vide { background: none; color: var(--e3); } </style>
