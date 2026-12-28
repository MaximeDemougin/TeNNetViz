<script>
  // Un pourcentage : vert, ca rapporte ; rouge, ca coute. Plus le fond est plein,
  // plus c'est fort. Gris : trop peu de paris pour juger, ou une `offre` sans interet.
  import { pourcent } from '../lib/format.js';
  let { v, vert = 5, peu = false, offre = false, d = 1 } = $props();
  const force = $derived(Math.abs(v) >= 10 ? 32 : Math.abs(v) >= vert ? 18 : 0);
</script>

{#if v === null || v === undefined}<span class="gris">—</span>{:else}<span class={peu || (offre && v < 0) ? 'gris' : v < 0 ? 'moins' : ''} style:--p="{force}%">{pourcent(v, d)}</span>{/if}

<style> span { --n: var(--vert); display: inline-block; min-width: 68px; text-align: center; border-radius: 9px; padding: 4px 9px; font-weight: 600; line-height: 1.3; color: var(--n); background: color-mix(in srgb, var(--n) var(--p), transparent); white-space: nowrap; transition: background 0.2s, color 0.2s; } .moins { --n: var(--rouge); } :global(tr.clic:hover) span:not(.gris) { background: var(--n); color: var(--fond); } .gris { background: none; color: var(--e3); font-weight: 400; } </style>
