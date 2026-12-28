<script>
  import RangPari from '../composants/RangPari.svelte';
  import Retour from '../composants/Retour.svelte';
  import Segments from '../composants/Segments.svelte';
  import Suite from '../composants/Suite.svelte';
  import { synthese } from '../lib/calculs.js';
  import { argent, chercher, etat } from '../lib/etat.svelte.js';
  import { JOUR, MOIS_LONGS, pluriel, ton } from '../lib/format.js';
  let q = $state(''), issue = $state('tous'), n = $state(50);
  const trouves = $derived(chercher(etat.retenus, q).filter((o) => issue === 'tous' || (issue === 'gagnes') === o.gain > 0)), s = $derived(synthese(trouves));
  $effect.pre(() => { trouves; n = 50; });
  const long = (j) => { const x = new Date(j * JOUR); return `${x.getUTCDate()} ${MOIS_LONGS[x.getUTCMonth()]}${etat.saison === 'Toutes' ? ` ${x.getUTCFullYear()}` : ''}`; };
  const jours = $derived.by(() => { const G = new Map(); for (const o of trouves.slice(-n).reverse()) { if (!G.has(o.jour)) G.set(o.jour, []); G.get(o.jour).push(o); } const tout = new Map(); for (const o of trouves) tout.set(o.jour, (tout.get(o.jour) ?? 0) + o.gain); return [...G].map(([j, l]) => ({ j, l, gain: tout.get(j) })); });
</script>

<div class="page">
  <Retour titre="Tous les paris" />
  <section>
    <div class="outils"><input class="champ" type="search" placeholder="Joueur, tournoi, score" aria-label="Chercher dans les paris" bind:value={q} /><Segments nom="Issue" options={[['tous', 'Tous'], ['gagnes', 'Gagnés'], ['perdus', 'Perdus']]} valeur={issue} changer={(v) => (issue = v)} /></div>
    <p class="phrase bilan">{pluriel(s.paris, 'pari')}, <b class={ton(s.gain)}>{argent(s.gain)}</b></p>
    {#each jours as g (g.j)}<h2><span>{long(g.j)}</span><span class={ton(g.gain)}>{argent(g.gain)}</span></h2>{#each g.l as o (o.rang)}<RangPari {o} />{/each}{:else}<p class="vide">Aucun pari ne correspond.</p>{/each}
    <Suite reste={trouves.length - n} plus={() => (n += 60)} />
  </section>
</div>

<style> .outils { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; } .champ { width: 300px; } .bilan { margin: 14px 0 0; } h2 { display: flex; justify-content: space-between; color: var(--e2); font-size: 16px; font-weight: 500; letter-spacing: 0; margin: 26px 0 2px; } @media (max-width: 900px) { .champ { width: 100%; } } </style>
