<script>
  // Les quatorze derniers paris de chaque circuit, du plus ancien au plus recent.
  import { ORDRES } from '../lib/calculs.js';
  import { precis } from '../lib/etat.svelte.js';
  import { date } from '../lib/format.js';
  let { paris, choisir } = $props();
  const L = $derived(ORDRES.Compétition.map((k) => [k, paris.filter((o) => o.circuit === k).slice(-14)]).filter(([, l]) => l.length));
</script>

<div class="ct"><h2>Forme, 14 derniers paris</h2>
  {#if L.length}<div class="forme">{#each L as [k, l] (k)}<b class="c {k}">{k}</b><div>{#each l as o (o.rang)}<button type="button" class={{ g: o.gain > 0 }} title="{o.joueur}, {date(o.jour)} : {precis(o.gain)}" aria-label="{o.joueur}, {date(o.jour)}, {o.gain > 0 ? 'gagné' : 'perdu'}" onclick={() => choisir(o)}>{o.gain > 0 ? 'G' : 'P'}</button>{/each}{#each { length: 14 - l.length } as _, i (i)}<i></i>{/each}</div>{/each}</div>{:else}<p class="vide">Aucun pari réglé.</p>{/if}
</div>

<style>
  .ct { padding: 14px 18px; } h2 { font-size: 16px; margin-bottom: 10px; } .forme { display: grid; grid-template-columns: 70px 1fr; gap: 9px 8px; align-items: center; } .forme div { display: flex; gap: 4px; } button, i { flex: 1; height: 22px; border-radius: 5px; } i { background: var(--leve); } button { text-align: center; font-size: 12.500px; font-weight: 700; color: #0c0e12; background: var(--rouge); transition: filter 0.2s; } .g { background: var(--vert); } button:hover { filter: brightness(1.2); }
  @media (max-width: 600px) { .ct { padding: 14px; } .forme { grid-template-columns: 62px 1fr; } .forme div { gap: 3px; } button, i { height: 34px; } }
</style>
