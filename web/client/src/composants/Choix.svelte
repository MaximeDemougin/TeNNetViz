<script>
  // Un choix parmi quelques-uns, en boutons ronds comme sur le site d'origine.
  let { options, valeur = $bindable(), nom } = $props();
  const O = $derived(options.map((o) => (Array.isArray(o) ? o : [o, o])));
  let boite;
  function clavier(e) {
    const pas = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
    if (!pas) return;
    e.preventDefault();
    const k = (O.findIndex(([v]) => v === valeur) + pas + O.length) % O.length;
    valeur = O[k][0]; boite.children[k].focus();
  }
</script>

<div role="radiogroup" aria-label={nom} tabindex="-1" bind:this={boite} onkeydown={clavier}>
  {#each O as [v, texte] (v)}<button type="button" role="radio" aria-checked={v === valeur} tabindex={v === valeur ? 0 : -1} onclick={() => (valeur = v)}>{texte}</button>{/each}
</div>

<style>
  div { display: flex; flex-wrap: wrap; gap: 2px 18px; }
  button { display: flex; align-items: center; gap: 8px; min-height: 34px; color: #c8ccd5; white-space: nowrap; } button:hover, [aria-checked='true'] { color: #fff; }
  button::before { content: ''; width: 16px; height: 16px; border-radius: 50%; border: 1.5px solid #59606e; } [aria-checked='true']::before { border: 5px solid var(--vert); background: #fff; }
  @media (max-width: 900px) { div { flex-wrap: nowrap; overflow-x: auto; margin-inline: -14px; padding-inline: 14px; scrollbar-width: none; } button { flex: none; min-height: 44px; } }
</style>
