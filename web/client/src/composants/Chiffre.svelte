<script>
  // Un nombre dont chaque chiffre roule jusqu'a sa valeur. `vif` : pendant qu'on
  // parcourt la courbe, il suit le doigt sans rouler.
  let { valeur, vif = false } = $props();
  // Cle depuis la DROITE : les unites restent les unites quand un chiffre
  // s'ajoute devant.
  let cases = $derived([...valeur].map((c, i, t) => ({ c, cle: t.length - i, chiffre: /\d/.test(c) })));
</script>

<span class={['nombre', { vif }]}><span class="cache">{valeur}</span><span aria-hidden="true">{#each cases as x (x.cle + (x.chiffre ? 'n' : x.c))}{#if x.chiffre}<span class="case"><b>{x.c}</b><span class="bande" style:--d={x.c}>{#each { length: 10 } as _, k}<i>{k}</i>{/each}</span></span>{:else}<span class="signe">{x.c}</span>{/if}{/each}</span></span>

<style>
  .nombre { display: inline-block; white-space: pre; line-height: 1; }
  .case { display: inline-block; position: relative; overflow: hidden; height: 1em; vertical-align: top; }
  .case b { visibility: hidden; font-weight: inherit; }
  .signe { display: inline-block; height: 1em; vertical-align: top; white-space: pre; }
  .bande { position: absolute; inset: 0 0 auto 0; text-align: center; transform: translateY(calc(var(--d) * -10%)); transition: transform 0.65s cubic-bezier(0.2, 0.9, 0.25, 1); }
  .vif .bande { transition: none; }
  .bande i { display: block; height: 1em; font-style: normal; }
</style>
