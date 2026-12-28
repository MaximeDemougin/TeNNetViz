<script>
  // Une carte coloree : un chiffre, une precision, et ses petites barres.
  import Icone from './Icone.svelte';
  let { teinte = 'vert', icone, titre, coin = '', valeur, children, barres = null } = $props();
</script>

<div class="k" style:--t="var(--{teinte})">
  <p class="t"><Icone nom={icone} />{titre}{#if coin}<span>{coin}</span>{/if}</p>
  <p class="g">{valeur}</p>
  <p class="s">{@render children?.()}</p>
  {#if barres}<div class="pb">{#each barres as b, i (i)}<span class={{ n: b.v < 0 }} title={b.titre} style:--y="{b.y}%" style:--h="{b.h}%"></span>{/each}</div>{/if}
</div>

<style>
  .k { border: 1px solid color-mix(in srgb, var(--t) 26%, transparent); background: var(--carte); border-radius: 12px; padding: 14px 16px; }
  .t { display: flex; align-items: center; gap: 8px; color: var(--e2); font-size: 15px; white-space: nowrap; } .t :global(svg) { color: var(--t); } .t span { margin-left: auto; font-size: 14px; }
  .g { font-size: 32px; font-weight: 700; line-height: 1.2; color: var(--t); white-space: nowrap; margin-top: 2px; }
  .s { color: var(--e2); font-size: 15px; min-height: 21px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .pb { display: flex; gap: 3px; height: 40px; margin-top: 10px; } .pb span { flex: 1; max-width: 26px; position: relative; }
  .pb span::after { content: ''; position: absolute; inset-inline: 0; top: var(--y); height: var(--h); border-radius: 2px; background: var(--t); opacity: 0.85; } .pb .n::after { background: var(--rouge); } .pb span:hover::after { opacity: 1; filter: brightness(1.25); }
  @media (max-width: 900px) { .k { padding: 12px 13px; } .t { font-size: 14px; } .t :global(svg) { display: none; } .t span { font-size: 13px; } .g { font-size: 26px; } .s { font-size: 14px; white-space: normal; } }
</style>
