<script>
  // Ce que le modele voit, contre ce que la cote paie.
  import { nombre } from '../lib/format.js';
  let { juste, cote } = $props();
  const m = $derived(juste ? 100 / juste : null), k = $derived(cote ? 100 / cote : null), fin = $derived(nombre(m) === nombre(k) ? 1 : 0);
</script>

{#if m !== null && k !== null}
  <div class="avis"><p><span>Chances selon le modèle <b>{nombre(m, fin)} %</b></span><span>la cote <b>{nombre(k, fin)} %</b></span></p>
    <div class="barre" role="img" aria-label="Modèle {nombre(m)} %, cote {nombre(k)} %"><i class={{ bon: m > k }} style:width="{m}%"></i><em style:left="{k}%"></em></div></div>
{/if}

<style>
  .avis { display: grid; gap: 11px; } p { display: flex; justify-content: space-between; gap: 10px; color: var(--e2); flex-wrap: wrap; } b { color: var(--encre); } .barre { position: relative; height: 10px; border-radius: 9px; background: var(--leve2); } i { position: absolute; inset: 0 auto 0 0; border-radius: 9px; background: var(--e3); transform-origin: 0 0; animation: pousser 0.8s var(--souple) 0.1s backwards; transition: width 0.6s var(--souple); } .bon { background: var(--vert); } @keyframes pousser { from { transform: scaleX(0); } }
  em { position: absolute; top: -5px; bottom: -5px; width: 3px; margin-left: -1px; border-radius: 3px; background: var(--encre); box-shadow: 0 0 0 3px var(--fond-ici, var(--leve)); transition: left 0.6s var(--souple); }
</style>
