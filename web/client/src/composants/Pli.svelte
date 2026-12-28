<script>
  // Le detail reste ferme tant qu'on ne le demande pas.
  import Icone from './Icone.svelte';
  import { ouvrir } from '../lib/mouvement.js';
  let { titre, aide = '', children } = $props();
  let ouvert = $state(false);
</script>

<section>
  <h2><button type="button" aria-expanded={ouvert} onclick={() => (ouvert = !ouvert)}><span>{titre}{#if aide}<small>{aide}</small>{/if}</span><i class={{ la: ouvert }}><Icone nom="croix" taille={17} /></i></button></h2>
  {#if ouvert}<div transition:ouvrir><div class="dans">{@render children()}</div></div>{/if}
</section>

<style>
  section { border-top: 1px solid var(--trait); } section:global(:last-child) { border-bottom: 1px solid var(--trait); } button { display: flex; align-items: center; justify-content: space-between; gap: 16px; width: 100%; min-height: 72px; font-weight: 500; font-size: 19px; letter-spacing: -0.01em; } small { display: block; font-size: 15.500px; font-weight: 400; letter-spacing: 0; }
  i { display: grid; place-items: center; width: 34px; height: 34px; flex: none; border-radius: 50%; color: var(--e2); transition: rotate 0.5s var(--souple), background 0.2s; } button:hover i { background: var(--leve2); } .la { rotate: 45deg; } .dans { padding: 6px 0 34px; }
</style>
