<script>
  // Un geste ne se devine pas : on le dit une fois, la premiere. La liste reste dans le menu.
  import { fly } from 'svelte/transition';
  import { garder, lireGarde } from '../lib/garde.js';
  import { tactile } from '../lib/gestes.svelte.js';
  import { calme } from '../lib/mouvement.js';
  import Gestes from './Gestes.svelte';
  let la = $state(false);
  $effect(() => { if (!tactile || lireGarde('gestes') === '1') return; const t = setTimeout(() => (la = true), 1400); return () => clearTimeout(t); });
  function fermer() { la = false; garder('gestes', '1'); }
</script>

{#if la}<aside class="astuce" aria-label="Les gestes" transition:fly={{ y: 40, duration: calme ? 0 : 320 }}><Gestes /><button type="button" onclick={fermer}>Compris</button></aside>{/if}

<style>
  .astuce { position: fixed; z-index: 35; inset: auto 12px calc(78px + env(safe-area-inset-bottom)); padding: 18px 20px 16px; border-radius: 20px; background: var(--leve2); box-shadow: var(--ombre2); } button { width: 100%; height: 48px; margin-top: 14px; border-radius: 99px; background: var(--encre); color: var(--fond); font-weight: 600; text-align: center; }
</style>
