<script>
  // Un choix court : une pastille glisse sous le mot choisi.
  let { options, valeur, changer, nom } = $props();
  let boite = $state(), place = $state.raw(null);
  const k = $derived(options.findIndex(([v]) => v === valeur));
  $effect(() => {
    const mesurer = () => { const b = boite?.querySelectorAll('button')[k]; place = b ? { x: b.offsetLeft, l: b.offsetWidth } : null; };
    options; mesurer(); const o = new ResizeObserver(mesurer); o.observe(boite); document.fonts?.ready.then(mesurer); return () => o.disconnect();
  });
  function clavier(e) { const p = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (!p) return; e.preventDefault(); const n = (Math.max(k, 0) + p + options.length) % options.length; changer(options[n][0]); boite.querySelectorAll('button')[n].focus(); }
</script>

<div role="radiogroup" aria-label={nom} tabindex="-1" bind:this={boite} onkeydown={clavier}>
  {#if place}<i style:transform="translateX({place.x}px)" style:width="{place.l}px"></i>{/if}
  {#each options as [v, texte, n], i (v)}<button type="button" role="radio" aria-checked={i === k} tabindex={i === Math.max(k, 0) ? 0 : -1} onclick={() => changer(v)}>{texte}{#if n !== undefined}<small>{n}</small>{/if}</button>{/each}
</div>

<style>
  div { position: relative; display: inline-flex; } i { position: absolute; inset: 0 auto 0 0; background: var(--leve2); border-radius: 99px; transition: transform 0.45s var(--souple), width 0.45s var(--souple); }
  button { position: relative; min-height: 38px; padding: 0 16px; color: var(--e2); white-space: nowrap; transition: color 0.2s; } button:hover, [aria-checked='true'] { color: var(--encre); } small { margin-left: 7px; color: var(--e3); }
  @media (max-width: 900px) { button { min-height: 44px; padding: 0 14px; } }
</style>
