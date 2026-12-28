<script>
  // Ce que le geste en cours va faire, dit pendant qu'on le fait.
  import Icone from './Icone.svelte';
  import { SEUIL, TIRE } from '../lib/gestes.svelte.js';
  let { g, voisin, charge } = $props();
  const p = $derived(g.dx ? voisin(g.dx < 0 ? 1 : -1) : null), part = $derived(Math.min(1, Math.abs(g.dx) / SEUIL)), tire = $derived(charge ? TIRE : g.dy);
</script>

{#if p}<p class={['cote', { droite: g.dx < 0, assez: part >= 1 }]} style:--p={part} aria-hidden="true"><Icone nom={p.icone} taille={20} /><span>{p.court ?? p.nom}</span></p>{/if}
{#if tire > 2}<p class={['tire', { assez: tire >= TIRE, charge }]} style:--y="{tire}px" role="status"><i style:rotate="{tire * 5}deg" aria-hidden="true"></i>{charge ? 'Actualisation…' : tire >= TIRE ? 'Lâche pour actualiser' : 'Tire pour actualiser'}</p>{/if}

<style>
  .cote { position: fixed; z-index: 30; top: 42%; left: 12px; display: grid; justify-items: center; gap: 5px; padding: 14px 16px; border-radius: 20px; background: var(--leve2); color: var(--e2); font-weight: 600; opacity: var(--p); transform: translateX(calc((var(--p) - 1) * 40px)) scale(calc(0.8 + var(--p) * 0.2)); pointer-events: none; } .droite { left: auto; right: 12px; transform: translateX(calc((1 - var(--p)) * 40px)) scale(calc(0.8 + var(--p) * 0.2)); } .cote.assez { background: var(--encre); color: var(--fond); }
  .tire { position: fixed; z-index: 30; top: calc(env(safe-area-inset-top) - 30px); left: 50%; display: flex; align-items: center; gap: 10px; padding: 9px 18px; border-radius: 99px; background: var(--leve2); color: var(--e2); white-space: nowrap; transform: translate(-50%, var(--y)); pointer-events: none; } .tire.assez { background: var(--encre); color: var(--fond); } .tire i::before { content: '🎾'; font-style: normal; display: block; line-height: 1.2; } .charge i { animation: tourner 0.8s linear infinite; } @keyframes tourner { to { transform: rotate(360deg); } }
</style>
