<script>
  // Les derniers paris, un trait chacun. Survoler en lit un.
  import { argent, jour, lire } from '../lib/format.js';
  let { paris, unites } = $props();
  let vise = $state(null);
  const borne = $derived.by(() => { const g = paris.map((p) => Math.abs(p.gain)).sort((a, b) => a - b); return g[Math.floor(g.length * 0.95)] || g.at(-1) || 1; });
  const gagnes = $derived(paris.filter((p) => p.gain > 0).length);
  const p = $derived(vise === null ? null : paris[vise]);
</script>

<div class="forme" role="group" aria-label="{gagnes} gagnés sur les {paris.length} derniers paris" onpointerleave={() => (vise = null)}>
  <div class="traits">
    {#each paris as q, i (i)}
      <span class={[q.gain >= 0 ? 'haut' : 'sous', { vise: vise === i }]} onpointerenter={() => (vise = i)} aria-hidden="true"><i style:height="{Math.max(5, Math.min(1, Math.abs(q.gain) / borne) * 50)}%"></i></span>
    {/each}
  </div>
  <p>{#if p}<b class={p.gain >= 0 ? 'gain' : 'perte'}>{argent(p.gain, unites, true)}</b> {p.joueur}, {jour(lire(p.quand))}{:else}{gagnes} gagnés sur {paris.length}{/if}</p>
</div>

<style>
  .traits { display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); height: 92px; background: linear-gradient(var(--neutre), var(--neutre)) center / 100% 1px no-repeat; }
  span { position: relative; }
  i { position: absolute; left: 14%; right: 14%; transition: filter 0.15s; }
  .haut i { bottom: 50%; background: var(--vert); border-radius: 99px 99px 0 0; }
  .sous i { top: 50%; background: var(--perte); border-radius: 0 0 99px 99px; }
  .traits:hover span:not(.vise) i { opacity: 0.45; }
  p { min-height: 1.5em; margin-top: 6px; color: var(--encre2); } b { font-weight: 700; }
</style>
