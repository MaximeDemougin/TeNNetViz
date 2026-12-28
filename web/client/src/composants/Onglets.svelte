<script>
  // Des onglets soulignes ; le trait glisse de l'un a l'autre.
  let { options, valeur, changer, nom } = $props();
  let barre = $state(), trait = $state.raw(null);
  $effect(() => { const m = () => { const b = barre?.querySelector('[aria-selected=true]'); trait = b && { x: b.offsetLeft, l: b.offsetWidth }; }; valeur; options; m(); const o = new ResizeObserver(m); o.observe(barre); document.fonts?.ready.then(m); return () => o.disconnect(); });
  function clavier(e) { const p = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (!p) return; e.preventDefault(); const k = (options.findIndex(([v]) => v === valeur) + p + options.length) % options.length; changer(options[k][0]); barre.querySelectorAll('button')[k].focus(); }
</script>

<div role="tablist" aria-label={nom} tabindex="-1" bind:this={barre} onkeydown={clavier}>{#each options as [v, t, n] (v)}<button type="button" role="tab" aria-selected={v === valeur} tabindex={v === valeur ? 0 : -1} onclick={() => changer(v)}>{t}{#if n !== undefined}<small>{n}</small>{/if}</button>{/each}{#if trait}<i style:transform="translateX({trait.x}px)" style:width="{trait.l}px"></i>{/if}</div>

<style>
  div { position: relative; display: flex; gap: 22px; padding: 0 18px; border-bottom: 1px solid var(--trait); overflow-x: auto; scrollbar-width: none; } button { flex: none; height: 44px; font-weight: 600; color: var(--e2); white-space: nowrap; transition: color 0.2s; } button:hover, [aria-selected='true'] { color: var(--encre); } small { margin-left: 6px; } i { position: absolute; left: 0; bottom: 0; height: 3px; background: var(--vert); transition: transform 0.4s var(--souple), width 0.4s var(--souple); }
</style>
