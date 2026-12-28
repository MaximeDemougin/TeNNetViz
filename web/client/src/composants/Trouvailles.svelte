<script>
  // Remplace « Insights automatiques », qui classait les trois meilleurs et les
  // trois pires groupes de dix paris : il y en a toujours, meme sans rien a dire.
  import Fourchette from './Fourchette.svelte';
  import { trouvailles } from '../lib/calculs.js';
  import { argent, etat } from '../lib/etat.svelte.js';
  import { nombre, pluriel, pourcent, ton } from '../lib/format.js';
  let { paris } = $props();
  let t = $state.raw(null);
  // Vingt mille tirages : une fois le curseur pose, pas a chaque pixel.
  $effect(() => { const d = paris, m = setTimeout(() => (t = trouvailles(d)), 140); return () => clearTimeout(m); });
</script>

{#if t}
  {#if !t.juges}<p class="vide">Il faut au moins 30 matchs dans une catégorie pour en dire quelque chose.</p>
  {:else}
    <p class="phrase">{t.sorties.length ? `${pluriel(t.sorties.length, 'catégorie')} sur ${t.juges} ${t.sorties.length > 1 ? 'sortent' : 'sort'} de ce que le hasard produit.` : `Aucune des ${t.juges} catégories ne sort de ce que le hasard produit.`} Le hasard seul en ferait sortir environ <b>{nombre(t.attendues)}</b> : prends-les comme des pistes à vérifier, jamais comme une règle de pari.</p>
    {#if t.sorties.length}<ul>{#each t.sorties as r (r.dimension + r.nom)}<li><button type="button" aria-pressed={etat.estFiltre(r.dimension, r.nom)} onclick={() => etat.filtrerSur(r.dimension, r)}>
      <span class="q">{r.dimension}</span><b>{r.nom}</b><strong class={ton(r.roi)}>{pourcent(r.roi)}</strong><span class="q">{pluriel(r.paris, 'pari')}, {argent(r.gain)}</span><Fourchette roi={r.roi} bas={r.bas} haut={r.haut} attendu={r.roiAttendu} verdict={r.verdict} max={60} /></button></li>{/each}</ul>{/if}
  {/if}
{/if}

<style>
  ul { display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); gap: 12px; margin-top: 14px; } button { display: grid; grid-template-columns: 1fr auto; gap: 1px 12px; align-items: baseline; width: 100%; padding: 13px 16px; border: 1px solid var(--trait); border-radius: 12px; background: var(--carte); } button:hover { border-color: var(--trait2); } button[aria-pressed='true'] { border-color: var(--vert); }
  .q { color: var(--e2); font-size: 15px; } button > .q:first-child { grid-column: 1 / -1; } b { font-size: 18px; } strong { font-size: 21px; } button > :global(.j) { align-self: center; width: 96px; }
</style>
