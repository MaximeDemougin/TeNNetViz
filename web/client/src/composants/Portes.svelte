<script>
  // Cinq portes. En haut sur un ordinateur, sous le pouce au telephone.
  import Icone from './Icone.svelte';
  import Logo from './Logo.svelte';
  import { etat } from '../lib/etat.svelte.js';
  import { PORTES } from '../lib/pages.js';
  let boite = $state(), place = $state.raw(null);
  const ici = $derived(PORTES.find((p) => p.cle === etat.page)?.cle ?? 'plus');
  $effect(() => {
    const mesurer = () => { const b = boite?.querySelector(`[href="#${ici}"]`); place = b && { x: b.offsetLeft, l: b.offsetWidth }; };
    mesurer(); const o = new ResizeObserver(mesurer); o.observe(boite); document.fonts?.ready.then(mesurer); return () => o.disconnect();
  });
</script>

<header>
  <a class="logo" href="#saison" aria-label="TeNNet, la saison"><Logo /></a>
  <nav aria-label="Pages" bind:this={boite}>
    {#if place}<i style:transform="translateX({place.x}px)" style:width="{place.l}px"></i>{/if}
    {#each PORTES as p (p.cle)}<a href="#{p.cle}" aria-current={p.cle === ici ? 'page' : undefined}><Icone nom={p.icone} taille={21} /><span>{p.nom}{#if p.cle === 'plus' && etat.alertes.length}<em><span class="cache">, {etat.alertes.length} à vérifier</span></em>{/if}</span></a>{/each}
  </nav>
</header>

<style>
  header { position: sticky; top: 0; z-index: 20; height: 76px; display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; padding: 0 28px; background: linear-gradient(var(--fond) 55%, transparent); view-transition-name: portes; } .logo { justify-self: start; }
  nav { position: relative; display: flex; } i { position: absolute; inset: 0 auto 0 0; border-radius: 99px; background: var(--leve2); transition: transform 0.55s var(--souple), width 0.55s var(--souple); }
  a { text-decoration: none; } nav a { position: relative; display: flex; align-items: center; min-height: 42px; padding: 0 19px; color: var(--e2); transition: color 0.25s; } nav a:hover, [aria-current] { color: var(--encre); } nav :global(svg) { display: none; } nav a > span { position: relative; }
  em { position: absolute; top: 2px; right: -9px; width: 6px; height: 6px; border-radius: 50%; background: var(--ambre); }
  @media (max-width: 900px) {
    header { position: fixed; inset: auto 0 0; height: auto; display: block; padding: 6px 8px calc(6px + env(safe-area-inset-bottom)); background: rgb(19 20 24 / 0.95); backdrop-filter: blur(22px) saturate(1.5); } .logo { display: none; }
    nav { justify-content: space-between; } nav a { flex: 1; flex-direction: column; justify-content: center; gap: 3px; min-height: 54px; padding: 0; font-size: 13px; } nav :global(svg) { display: block; } i { background: rgb(255 255 255 / 0.08); border-radius: 16px; }
  }
</style>
