<script>
  // Un chiffre, sa couleur, et ses petites barres dans le temps.
  import Icone from './Icone.svelte';
  import Nombre from './Nombre.svelte';
  let { teinte, icone, titre, valeur, barres = [], children } = $props();
  const hi = $derived(Math.max(0, ...barres.map((b) => b.v))), H = $derived(hi - Math.min(0, ...barres.map((b) => b.v)) || 1);
</script>

<div class={['k', { nu: !barres.length }]} style:--t="var(--{teinte})">
  <h3><span><Icone nom={icone} taille={16} trait={1.8} /></span>{titre}</h3>
  <p class="n"><Nombre valeur={valeur.replaceAll('\u202f', '\u00a0')} /></p><p class="s">{@render children()}</p>
  {#if barres.length}<div class="bars" aria-hidden="true">{#each barres as b, i (i)}<u class={{ moins: b.v < 0 }} title={b.titre} style:--y="{((hi - Math.max(b.v, 0)) / H) * 100}%" style:--h="{Math.max(3, (Math.abs(b.v) / H) * 100)}%"></u>{/each}</div>{/if}
</div>

<style>
  .k { background: var(--carte); border-radius: 16px; padding: 14px 16px 13px; display: grid; grid-template-columns: minmax(max-content, 1fr) minmax(0, 104px); align-content: start; gap: 2px 12px; box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--t) 24%, transparent); } h3 { grid-column: 1 / -1; display: flex; align-items: center; gap: 9px; font-size: 15px; font-weight: 600; color: var(--e2); white-space: nowrap; } h3 span { flex: none; width: 26px; height: 26px; border-radius: 8px; display: grid; place-items: center; color: var(--t); background: color-mix(in srgb, var(--t) 17%, transparent); }
  .n { font-size: 33px; font-weight: 800; line-height: 1.1; color: var(--t); letter-spacing: -0.015em; white-space: nowrap; margin-top: 7px; } .s { font-size: 14px; color: var(--e2); white-space: nowrap; } .nu { grid-template-columns: minmax(0, 1fr) !important; } .nu .s { white-space: normal; }
  .bars { grid-row: 2 / 4; grid-column: 2; height: 54px; align-self: end; display: flex; justify-content: flex-end; gap: 3px; } u { flex: 1; max-width: 16px; position: relative; text-decoration: none; } u::after { content: ''; position: absolute; inset-inline: 0; top: var(--y); height: var(--h); background: var(--t); border-radius: 2px; transition: top 0.6s var(--souple), height 0.6s var(--souple); } .moins::after { background: var(--rouge); } u:hover::after { filter: brightness(1.3); }
  @media (max-width: 1360px) and (min-width: 1101px) { .k { grid-template-columns: minmax(max-content, 1fr) minmax(0, 78px); } .n { font-size: 28px; } .bars { gap: 2px; } }
  @media (max-width: 600px) { .k { grid-template-columns: 1fr; padding: 12px 13px; } h3 { font-size: 14px; gap: 7px; } h3 span { width: 22px; height: 22px; } .n { font-size: 27px; margin-top: 3px; } .s { font-size: 13.500px; } .bars { grid-row: auto; grid-column: 1; height: 30px; margin-top: 7px; justify-content: flex-start; } }
</style>
