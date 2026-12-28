<script>
  import { tactile } from '../lib/gestes.svelte.js';
  import { scale } from 'svelte/transition';
  import { bulle, fermer } from '../lib/bulle.svelte.js';
  let L = $state(0), H = $state(0), W = $state(0), V = $state(0);
  const d = $derived(bulle.dit), p = $derived(bulle.pos.current), o = $derived(bulle.ou), x = $derived(o?.ou === 'gauche' ? o.x - L - 14 : o?.ou === 'dessus' ? Math.min(W - L - 10, p.x - L / 2) : p.x + 18 + L > W - 10 ? p.x - 18 - L : p.x + 18), y = $derived(o?.ou === 'dessus' ? (o.y - H - 10 > 8 ? o.y - H - 10 : o.bas + 10) : Math.max(10, Math.min(V - H - 10, p.y - H / 2)));
</script>

<svelte:window bind:innerWidth={W} bind:innerHeight={V} onpointerdowncapture={(e) => e.pointerType === 'touch' && bulle.dit && fermer()} onscroll={() => bulle.dit && tactile && fermer()} />
{#if d}<div class="infobulle" aria-hidden="true" style:transform="translate({Math.max(10, x)}px, {y}px)" bind:offsetWidth={L} bind:offsetHeight={H}><div in:scale={{ start: 0.92, duration: 160 }}>
  {#if d.titre}<p class={['t', d.classe]}>{#if d.classe}<i></i>{/if}{d.titre}</p>{/if}{#if d.sous}<p class="s">{d.sous}</p>{/if}
  {#if d.lignes?.length}<dl>{#each d.lignes as [n, v, t], i (i)}<dt>{n}</dt><dd class={t}>{v}</dd>{/each}</dl>{/if}</div></div>{/if}

<style>
  .infobulle { position: fixed; inset: 0 auto auto 0; z-index: 90; pointer-events: none; max-width: 320px; } .infobulle > div { background: var(--b-fond); color: var(--b-encre); border-radius: 14px; padding: 11px 15px 12px; box-shadow: var(--ombre2); font-size: 15px; } .t { font-weight: 700; font-size: 16px; display: flex; align-items: center; gap: 8px; } .t i { width: 9px; height: 9px; border-radius: 50%; background: var(--c); } .s { color: var(--b-e2); }
  dl { display: grid; grid-template-columns: auto auto; gap: 3px 22px; margin-top: 7px; font-variant-numeric: tabular-nums; } dt { color: var(--b-e2); } dd { text-align: right; font-weight: 700; white-space: nowrap; } .v { color: var(--b-vert); } .r { color: var(--b-rouge); }
</style>
