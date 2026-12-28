<script>
  // Trois tuiles, trois couleurs. En choisir une filtre TOUTE la page.
  import { argent, pluriel } from '../lib/format.js';
  import { adoucir } from '../lib/serie.js';
  import Etiquette from './Etiquette.svelte';
  let { tuiles, choisi, choisir, unites, sobre = false } = $props();
  const L = 180, H = 44;
  function trait(points) {
    if (points.length < 2) return '';
    const v = points.map((p) => p.c), bas = Math.min(0, ...v), haut = Math.max(0, ...v), t0 = points[0].t, t1 = points.at(-1).t;
    return adoucir(points.map((p) => ((p.t - t0) / (t1 - t0 || 1)) * L), v.map((c) => 3 + ((haut - c) / (haut - bas || 1)) * (H - 6)));
  }
</script>

<div class={['tuiles', { sobre }]} role="group" aria-label="Compétitions">
  {#each tuiles as t (t.nom)}
    <button type="button" data-circuit={t.nom} aria-pressed={choisi === t.nom} onclick={() => choisir(choisi === t.nom ? null : t.nom)}>
      {#if sobre}<i></i><span>{t.nom}</span><b>{argent(t.gain, unites, true)}</b>{:else}<span class="haut"><Etiquette circuit={t.nom} /><span class="n">{pluriel(t.paris, 'pari')}</span></span>
      <span class="chiffre">{argent(t.gain, unites, true)}</span>
      <svg viewBox="0 0 {L} {H}" preserveAspectRatio="none" aria-hidden="true"><path d={trait(t.points)} /></svg>{/if}
    </button>
  {/each}
</div>

<style>
  .tuiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(0, 1fr)); grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); gap: 12px; }
  button { display: grid; gap: 8px; text-align: left; border: 0; border-radius: 22px; padding: 16px 18px 14px; background: color-mix(in srgb, var(--teinte) 13%, var(--plan)); transition: transform 0.2s cubic-bezier(0.3, 1.5, 0.5, 1), background 0.2s, color 0.2s; }
  /* Au doigt, un survol reste colle apres l'appui : reserve a la souris. */
  @media (hover: hover) { button:not([aria-pressed='true']):hover { transform: translateY(-3px); background: color-mix(in srgb, var(--teinte) 22%, var(--plan)); } }
  .haut { display: flex; justify-content: space-between; align-items: center; gap: 8px; } .n { color: var(--encre2); font-size: 0.92rem; white-space: nowrap; }
  .chiffre { font-size: 1.75rem; }
  svg { width: 100%; height: 44px; display: block; } path { fill: none; stroke: var(--teinte); stroke-width: 3; stroke-linejoin: round; stroke-linecap: round; vector-effect: non-scaling-stroke; }
  button[aria-pressed='true'] { background: var(--plein); color: var(--sur); } [aria-pressed='true'] .n { color: var(--sur); } [aria-pressed='true'] path { stroke: var(--sur); }
  [aria-pressed='true'] :global(span[data-circuit]) { background: var(--sur); color: var(--plein); }
  @media (max-width: 720px) { .tuiles { gap: 8px; } button { padding: 12px; border-radius: 18px; } .n, svg { display: none; } .chiffre { font-size: 1.22rem; } }
  .sobre { display: flex; flex-wrap: wrap; gap: 6px 34px; }
  .sobre button, .sobre button[aria-pressed='true'], .sobre button:not([aria-pressed='true']):hover { display: flex; align-items: center; gap: 10px; min-height: 44px; padding: 0; background: none; border-radius: 6px; color: var(--encre); transform: none; font-size: 1.08rem; }
  .sobre i { width: 12px; height: 12px; border-radius: 50%; background: var(--plein); } .sobre span { color: var(--encre2); } .sobre b { font-weight: 700; font-variant-numeric: tabular-nums; }
  .sobre button:hover span, .sobre [aria-pressed='true'] span { color: var(--encre); } .sobre [aria-pressed='true'] span { text-decoration: underline; text-decoration-color: var(--teinte); text-decoration-thickness: 3px; text-underline-offset: 7px; }
  @media (max-width: 720px) { .sobre { gap: 0 10px; justify-content: space-between; } .sobre button, .sobre button[aria-pressed='true'] { gap: 6px; font-size: 0.95rem; } .sobre i { width: 10px; height: 10px; } }
</style>
