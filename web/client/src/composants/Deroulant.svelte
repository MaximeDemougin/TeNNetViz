<script>
  // Un mot qu'on touche pour en choisir un autre.
  import { fly } from 'svelte/transition';
  import { cubicOut } from 'svelte/easing';
  import Icone from './Icone.svelte';
  let { options, valeur, changer, nom, children } = $props();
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
  <button type="button" class="mot" aria-haspopup="listbox" aria-expanded={ouvert} aria-label={nom} onclick={() => (ouvert = !ouvert)}>{@render children()}<span class={{ la: ouvert }}><Icone nom="bas" taille={15} /></span></button>
  {#if ouvert}<ul role="listbox" aria-label={nom} transition:fly={{ y: -6, duration: 200, easing: cubicOut }}>{#each options as [v, t] (v)}<li role="option" aria-selected={v === valeur}><button type="button" onclick={() => { changer(v); ouvert = false; }}>{t}</button></li>{/each}</ul>{/if}
</span>

<style>
  .d { position: relative; display: inline-block; } .mot { display: inline-flex; align-items: center; gap: 7px; min-height: 40px; } .mot span { display: grid; color: var(--e3); transition: rotate 0.3s var(--souple); } .la { rotate: 180deg; }
  ul { position: absolute; z-index: 12; left: -14px; top: calc(100% + 4px); min-width: 210px; padding: 6px; border-radius: 18px; background: #1f2228f5; backdrop-filter: blur(20px); box-shadow: 0 18px 50px rgb(0 0 0 / 0.5); font-size: 16px; font-weight: 400; letter-spacing: 0; }
  li button { width: 100%; min-height: 42px; padding: 0 14px; border-radius: 12px; color: var(--e2); white-space: nowrap; } li button:hover, li button:focus-visible { background: rgb(255 255 255 / 0.07); color: var(--encre); outline: 0; } [aria-selected='true'] button { color: var(--encre); font-weight: 600; }
</style>
