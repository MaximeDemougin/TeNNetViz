<script>
  // Surface et cote, ranges derriere un seul bouton.
  import { fly } from 'svelte/transition';
  import { cubicOut } from 'svelte/easing';
  import Icone from './Icone.svelte';
  import { ORDRES } from '../lib/calculs.js';
  import { etat } from '../lib/etat.svelte.js';
  let ouvert = $state(false), boite;
  const n = $derived((etat.f.filtres.Surface?.length ?? 0) + (etat.f.filtres.Cote?.length ?? 0));
</script>

<svelte:window onpointerdown={(e) => ouvert && !boite.contains(e.target) && (ouvert = false)} onkeydown={(e) => e.key === 'Escape' && (ouvert = false)} />
<div class="d" bind:this={boite}><button type="button" class="p" aria-expanded={ouvert} aria-haspopup="dialog" onclick={() => (ouvert = !ouvert)}><Icone nom="filtre" taille={16} />Filtres{#if n}<b>{n}</b>{/if}</button>
  {#if ouvert}<div class="volet" role="dialog" aria-label="Filtres" transition:fly={{ y: -8, duration: 200, easing: cubicOut }}>{#each ['Surface', 'Cote'] as k (k)}<h3>{k}</h3><div>{#each ORDRES[k] as x (x)}<button type="button" class="p" aria-pressed={etat.estFiltre(k, x)} onclick={() => etat.basculer(k, x)}>{x}</button>{/each}</div>{/each}</div>{/if}
</div>

<style>
  .d { position: relative; } .d > .p b { min-width: 22px; text-align: center; border-radius: 99px; background: var(--vert); color: #0c1512; font-size: 14px; } .volet { position: absolute; z-index: 32; right: 0; top: calc(100% + 8px); width: 340px; padding: 18px; border-radius: 20px; background: var(--leve); box-shadow: 0 20px 60px rgb(0 0 0 / 0.55); } .volet > div { display: flex; flex-wrap: wrap; gap: 6px; } .volet .p:not([aria-pressed='true']) { background: var(--leve2); } h3 { font-size: 16px; font-weight: 400; color: var(--e2); margin-bottom: 9px; } h3:not(:first-child) { margin-top: 18px; }
  @media (max-width: 900px) { .d { position: static; } .volet { position: fixed; inset: auto 14px calc(76px + env(safe-area-inset-bottom)); width: auto; } .volet .p { height: 44px; } }
</style>
