<script>
  // Des mots soulignes. Le trait suit la souris, et revient sur le mot choisi.
  let { options, valeur, changer, nom } = $props();
  let barre = $state(), trait = $state.raw(null), vise = $state(null);
  $effect(() => { const m = () => { const b = barre?.querySelectorAll('button')[vise ?? options.findIndex(([v]) => v === valeur)]; trait = b ? { x: b.offsetLeft, l: b.offsetWidth } : null; }; valeur; options; vise; m(); const o = new ResizeObserver(m); o.observe(barre); document.fonts?.ready.then(m); return () => o.disconnect(); });
  function clavier(e) { const p = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (!p) return; e.preventDefault(); const k = (options.findIndex(([v]) => v === valeur) + p + options.length) % options.length; changer(options[k][0]); barre.querySelectorAll('button')[k].focus(); }
</script>

<div role="tablist" aria-label={nom} tabindex="-1" bind:this={barre} onkeydown={clavier} onpointerleave={() => (vise = null)}>{#each options as [v, t, n], i (v)}<button type="button" role="tab" aria-selected={v === valeur} tabindex={v === valeur || (i === 0 && !options.some(([x]) => x === valeur)) ? 0 : -1} onclick={() => changer(v)} onpointerenter={(e) => e.pointerType === 'mouse' && (vise = i)}>{t}{#if n !== undefined}<small>{n}</small>{/if}</button>{/each}{#if trait}<i class={{ leger: vise !== null && options[vise]?.[0] !== valeur }} style:transform="translateX({trait.x}px)" style:width="{trait.l}px"></i>{/if}</div>

<style>
  div { position: relative; display: flex; gap: 26px; padding: 0 var(--bord); overflow-x: auto; scrollbar-width: none; } button { flex: none; height: 52px; color: var(--e2); white-space: nowrap; transition: color 0.2s; } button:hover, [aria-selected='true'] { color: var(--encre); } [aria-selected='true'] { font-weight: 600; } small { margin-left: 7px; } i { position: absolute; left: 0; bottom: 6px; height: 3px; border-radius: 5px; background: var(--encre); transition: transform 0.4s var(--souple), width 0.4s var(--souple), opacity 0.2s; } .leger { opacity: 0.45; }
  @media (max-width: 900px) { div { padding: 0 14px; gap: 22px; } }
</style>
