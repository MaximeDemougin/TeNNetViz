<script>
  // L'en-tete d'un groupe : le tournoi, son circuit, sa surface.
  import Icone from './Icone.svelte';
  import { TERRAIN } from '../lib/paris.js';
  let { nom, circuit, surface = '', suite = '', children } = $props();
</script>

<div class={circuit}><span><Icone nom="coupe" taille={18} trait={1.5} /></span><p><b>{nom}</b><small style:--s={TERRAIN[surface] ?? 'var(--e3)'} class={{ sans: !surface }}>{[circuit, surface, suite].filter(Boolean).join(', ')}</small></p>{@render children?.()}</div>

<style>
  div { display: flex; align-items: center; gap: 11px; padding: 9px 18px 7px; text-align: left; } span { width: 30px; height: 30px; border-radius: 9px; background: color-mix(in srgb, var(--c) 18%, transparent); color: var(--c); display: grid; place-items: center; flex: none; } p { flex: 1; } b { display: block; font-size: 15px; line-height: 1.15; } small { font-size: 13px; display: flex; align-items: center; gap: 6px; font-weight: 500; } small::before { content: ''; width: 13px; height: 8px; border-radius: 2px; background: var(--s); } .sans::before { display: none; }
  @media (max-width: 900px) { div { padding-inline: 14px; } }
</style>
