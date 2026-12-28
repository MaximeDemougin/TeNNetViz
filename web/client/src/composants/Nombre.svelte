<script>
  // Un nombre dont chaque chiffre roule jusqu'a sa valeur. `vif` : il suit le
  // doigt sur la courbe, sans rouler.
  let { valeur, vif = false } = $props();
  // Cle depuis la DROITE : les unites restent les unites quand un chiffre s'ajoute devant.
  const cases = $derived([...valeur].map((c, i, t) => ({ c, cle: t.length - i, chiffre: /\d/.test(c) })));
</script>

<span class={{ vif }}><span class="cache">{valeur}</span><span aria-hidden="true">{#each cases as x (x.cle + (x.chiffre ? 'n' : x.c))}{#if x.chiffre}<span class="case"><b>{x.c}</b><span class="bande" style:--d={x.c}>{#each { length: 10 } as _, k (k)}<i>{k}</i>{/each}</span></span>{:else}<span class="signe">{x.c}</span>{/if}{/each}</span></span>

<style>
  span { display: inline-block; white-space: pre; } .cache { display: block; } .case { position: relative; overflow: visible clip; height: 1em; line-height: 1; vertical-align: top; } .case b { visibility: hidden; font-weight: inherit; } .signe { height: 1em; line-height: 1; vertical-align: top; }
  .bande { position: absolute; inset: 0 0 auto 0; text-align: center; transform: translateY(calc(var(--d) * -10%)); transition: transform 0.8s var(--souple); } .vif .bande { transition: none; } i { display: block; height: 1em; line-height: 1; font-style: normal; }
</style>
