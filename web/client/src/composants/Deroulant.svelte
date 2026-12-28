<script>
  // Un mot qu'on touche pour en choisir un autre.
  import { fly } from 'svelte/transition';
  import { cubicOut } from 'svelte/easing';
  import Icone from './Icone.svelte';
  let { options, valeur, changer, nom, classe = 'mot', fleche = 15, children } = $props();
  let ouvert = $state(false), boite;
  function dehors(e) { if (ouvert && !boite.contains(e.target)) ouvert = false; }
  function clavier(e) {
    if (e.key === 'Escape' && ouvert) { e.stopPropagation(); ouvert = false; boite.querySelector('button').focus(); return; }
    const p = { ArrowDown: 1, ArrowUp: -1 }[e.key]; if (!p || !ouvert) return;
    e.preventDefault(); const b = [...boite.querySelectorAll('li button')], i = b.indexOf(document.activeElement); b[(i + p + b.length) % b.length].focus();
  }
</script>

<svelte:window onpointerdown={dehors} />
<span class="d" bind:this={boite} onkeydown={clavier} role="presentation">
  <button type="button" class={classe} aria-haspopup="listbox" aria-expanded={ouvert} aria-label={nom} onclick={() => (ouvert = !ouvert)}>{@render children()}<span class={['fl', { la: ouvert }]}><Icone nom="bas" taille={fleche} trait={2} /></span></button>
  {#if ouvert}<ul role="listbox" aria-label={nom} transition:fly={{ y: -6, duration: 200, easing: cubicOut }}>{#each options as [v, t] (v)}<li role="option" aria-selected={v === valeur}><button type="button" onclick={() => { changer(v); ouvert = false; }}>{t}</button></li>{/each}</ul>{/if}
</span>

<style>
  .d { position: relative; display: inline-block; } .mot { display: inline-flex; align-items: center; gap: 7px; min-height: 40px; } .fl { display: grid; color: var(--e2); transition: rotate 0.3s var(--souple); } :global(.on) > .fl { color: inherit; } .la { rotate: 180deg; }
  ul { position: absolute; z-index: 32; left: 0; top: calc(100% + 6px); min-width: 200px; max-height: 60vh; overflow: auto; padding: 6px; border-radius: 14px; background: var(--leve); box-shadow: var(--ombre2); font-size: 15px; font-weight: 600; letter-spacing: 0; }
  li button { width: 100%; min-height: 40px; padding: 0 12px; border-radius: 9px; color: var(--e2); white-space: nowrap; } li button:hover, li button:focus-visible { background: var(--leve3); color: var(--encre); outline: 0; } [aria-selected='true'] button { color: var(--encre); background: var(--leve2); }
  @media (max-width: 900px) { li button { min-height: 46px; } }
</style>
