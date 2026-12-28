<script>
  // Un montant et sa barre, de part et d'autre de zero : on compare sans lire.
  import { argent } from '../lib/etat.svelte.js';
  let { v, max } = $props();
</script>

<span class="part"><i aria-hidden="true"><em class={{ moins: v < 0 }} style:width="{(Math.abs(v) / (max || 1)) * 50}%"></em></i><b class={v < 0 ? 'r' : v > 0 ? 'v' : ''}>{argent(v)}</b></span>

<style>
  .part { display: grid; grid-template-columns: minmax(60px, 150px) 84px; justify-content: end; align-items: center; gap: 14px; } i { position: relative; height: 12px; background: linear-gradient(90deg, transparent calc(50% - 0.5px), var(--zero) 0 calc(50% + 0.5px), transparent 0); } em { position: absolute; left: 50%; height: 100%; border-radius: 0 5px 5px 0; background: var(--vert); transition: width 0.6s var(--souple); } .moins { left: auto; right: 50%; border-radius: 5px 0 0 5px; background: var(--rouge); } b { text-align: right; } @media (max-width: 900px) { .part { grid-template-columns: auto; } i { display: none; } }
</style>
