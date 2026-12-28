<script>
  // L'affichage epure : une ligne par match, rien autour. Le point dit le
  // circuit (en clair au survol, et pour qui ecoute la page).
  import Lien from './Lien.svelte';
  import { pluriel } from '../lib/format.js';
  let { titre, note = '', lignes, vide, max = 6 } = $props();
  let tout = $state(false);
</script>

<h2>{titre}{#if note}<span>{note}</span>{/if}</h2>
{#if lignes.length}
  <ol>
    {#each tout ? lignes : lignes.slice(0, max) as l (l.id)}
      <li data-circuit={l.circuit} title="{l.circuit}, contre {l.adverse}">
        <i></i><b><span class="cache">{l.circuit} : </span><Lien vers={l.lien}>{l.nom}</Lien></b><span class="quand">{l.quand}</span><span class={['valeur', l.ton]}>{l.valeur}</span>
      </li>
    {/each}
  </ol>
  {#if lignes.length > max}<button type="button" onclick={() => (tout = !tout)}>{tout ? 'En montrer moins' : `Voir ${pluriel(lignes.length - max, 'autre')}`}</button>{/if}
{:else}<p>{vide}</p>{/if}

<style>
  h2 { display: flex; justify-content: space-between; align-items: baseline; gap: 14px; font-size: 1.25rem; margin-bottom: 12px; } h2 span { font-size: 1rem; font-weight: 500; letter-spacing: 0; color: var(--encre2); }
  li { display: grid; grid-template-columns: 10px minmax(0, 1fr) auto 4.6rem; align-items: center; gap: 13px; min-height: 44px; }
  i { width: 10px; height: 10px; border-radius: 50%; background: var(--plein); }
  b { font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .quand { color: var(--encre2); font-variant-numeric: tabular-nums; white-space: nowrap; }
  .valeur { font-weight: 700; text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
  button { border: 0; background: none; padding: 0; min-height: 44px; margin-left: 23px; color: var(--encre2); font-weight: 600; } button:hover { color: var(--encre); }
  p { color: var(--encre2); padding: 10px 0; }
</style>
