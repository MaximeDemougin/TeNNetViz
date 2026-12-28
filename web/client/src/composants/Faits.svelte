<script>
  // Ce que la page a a dire, en une ligne : quelques chiffres, chacun avec son mot.
  // faits : { v, t, avant?, ton?, clic?, dit? } ; `clic` montre de quoi l'on parle.
  import { survol } from '../lib/bulle.svelte.js';
  let { faits, petit = false } = $props();
  const L = $derived(faits.filter(Boolean));
</script>

{#snippet un(f)}{#if f.avant}<span>{f.avant[0].toUpperCase() + f.avant.slice(1)}</span>{/if}<b class={f.ton}>{f.v}</b>{#if f.t}<span>{f.t}</span>{/if}{/snippet}

<div class={['faits', 'tab', { petit }]}>{#each L as f, i (i)}{#if f.clic}<button type="button" onclick={f.clic} {@attach survol(() => f.dit ?? null, null, null, 'dessus')}>{@render un(f)}</button>{:else}<p {@attach survol(() => f.dit ?? null, null, null, 'dessus')}>{@render un(f)}</p>{/if}{/each}</div>

<style>
  .faits { display: flex; flex-wrap: wrap; align-items: baseline; gap: 6px 34px; margin: -8px 0 6px; color: var(--e2); } p, button { display: inline-flex; align-items: baseline; gap: 7px; white-space: nowrap; min-height: 32px; align-content: center; transition: color 0.2s; } b { font-size: 20px; letter-spacing: -0.015em; }
  button { background: rgb(255 255 255 / 0.05); border-radius: 99px; padding: 0 15px; margin: -2px -16px -2px 0; min-height: 36px; align-items: center; transition: background 0.2s, color 0.2s; } button:hover { color: var(--encre); background: var(--leve2); } .petit { margin: 0; gap: 4px 24px; } .petit b { font-size: 17px; }
  @media (max-width: 900px) { .faits { gap: 0 20px; margin: 0; } p, button { white-space: normal; flex-wrap: wrap; column-gap: 7px; } p { min-height: 29px; } b { font-size: 18px; } button { min-height: 44px; margin: 4px -10px 4px 0; } .petit { gap: 0 16px; } .petit b { font-size: 16px; } }
</style>
