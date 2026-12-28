<script>
  // Trois chiffres au plus, sur une ligne : le nom, puis la valeur, toujours dans
  // cet ordre. Le reste se dit au survol, ou n'a pas sa place ici.
  // faits : { nom, v, ton?, clic?, dit? } ; `clic` montre de quoi l'on parle.
  import Emo from './Emo.svelte';
  import { survol } from '../lib/bulle.svelte.js';
  let { faits } = $props();
  const L = $derived(faits.filter(Boolean).slice(0, 3));
</script>

{#if L.length}<div class="faits tab">{#each L as f (f.nom)}<svelte:element this={f.clic ? 'button' : 'p'} type={f.clic ? 'button' : undefined} role={f.clic ? 'button' : undefined} onclick={f.clic} {@attach survol(() => f.dit ?? null, null, null, 'dessus')}><span><Emo de={f.nom} />{f.nom}</span><b class={f.ton}>{f.v}</b></svelte:element>{/each}</div>{/if}

<style>
  .faits { display: flex; gap: 32px; margin: -10px 0 4px; } p, button { display: flex; align-items: baseline; gap: 9px; min-height: 34px; align-items: center; white-space: nowrap; } span { color: var(--e2); transition: color 0.2s; } b { font-size: 17px; letter-spacing: -0.01em; } button:hover span { color: var(--encre); text-decoration: underline; text-underline-offset: 5px; }
  @media (max-width: 900px) { .faits { display: grid; grid-auto-flow: column; grid-auto-columns: auto; justify-content: start; gap: 20px; margin: 0 0 4px; } p, button { display: grid; justify-items: start; gap: 0; min-height: 48px; align-content: center; } span { font-size: 15px; } }
</style>
