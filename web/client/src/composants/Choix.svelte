<script>
  // Un choix parmi quelques-uns. Ce qui est choisi : clair sur sombre ; en
  // `sobre`, un simple trait dessous.
  let { options, valeur, changer, nom, sobre = false } = $props();
  let boite = $state(), place = $state.raw({ x: 0, l: 0 }), x = 0;
  const actif = $derived(options.findIndex((o) => o.v === valeur));
  function mesurer() {
    const b = boite?.querySelectorAll('button')[actif];
    // Rien de choisi : le curseur se referme sur place. `x` est garde a part,
    // car LIRE `place` ici relancerait l'effet qui l'ecrit, sans fin.
    if (b) x = b.offsetLeft;
    place = { x, l: b ? b.offsetWidth : 0 };
  }
  $effect(() => {
    actif; sobre; mesurer();
    const o = new ResizeObserver(mesurer);
    o.observe(boite);
    document.fonts?.ready.then(mesurer);
    return () => o.disconnect();
  });
  function clavier(e) {
    const pas = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
    if (!pas) return;
    e.preventDefault();
    const k = (Math.max(actif, 0) + pas + options.length) % options.length;
    changer(options[k].v);
    boite.querySelectorAll('button')[k].focus();
  }
</script>

<div class={['choix', { sobre }]} role="radiogroup" aria-label={nom} tabindex="-1" bind:this={boite} onkeydown={clavier}>
  <span class="curseur" style:transform="translateX({place.x}px)" style:width="{place.l}px"></span>
  {#each options as o, i (o.v)}
    <button type="button" role="radio" aria-checked={i === actif} tabindex={i === Math.max(actif, 0) ? 0 : -1} onclick={() => changer(o.v)}>{o.nom}</button>
  {/each}
</div>

<style>
  .choix { position: relative; display: inline-flex; background: var(--creux); border-radius: 99px; padding: 4px; }
  .curseur { position: absolute; left: 0; top: 4px; bottom: 4px; background: var(--encre); border-radius: 99px;
    transition: transform 0.38s cubic-bezier(0.3, 1.3, 0.5, 1), width 0.3s; }
  button { position: relative; border: 0; background: none; padding: 0 18px; min-height: 38px; font-weight: 600; color: var(--encre2); white-space: nowrap; border-radius: 99px; transition: color 0.2s; }
  button:hover { color: var(--encre); }
  button[aria-checked='true'], button[aria-checked='true']:hover { color: var(--fond); }
  @media (max-width: 720px) { button { padding: 0 14px; min-height: 42px; } }
  .sobre { background: none; padding: 0; gap: 22px; } .sobre button { padding: 0; border-radius: 0; } .sobre .curseur { top: auto; bottom: 3px; height: 3px; }
  .sobre button[aria-checked='true'], .sobre button[aria-checked='true']:hover { color: var(--encre); }
</style>
