<script>
  import Fourchette from '../composants/Fourchette.svelte';
  import RangPari from '../composants/RangPari.svelte';
  import Retour from '../composants/Retour.svelte';
  import Segments from '../composants/Segments.svelte';
  import Suite from '../composants/Suite.svelte';
  import { fourchette, joueurs, sansAccents } from '../lib/calculs.js';
  import { argent, etat } from '../lib/etat.svelte.js';
  import { nombre, pluriel, pourcent, ton } from '../lib/format.js';
  import { ouvrir } from '../lib/mouvement.js';
  let q = $state(''), ordre = $state('paris'), ouvert = $state(null), n = $state(40);
  const J = $derived(joueurs(etat.retenus)), V = $derived(J.filter((j) => sansAccents(j.nom).includes(sansAccents(q.trim()))).sort((a, b) => (ordre === 'paris' ? 0 : ordre === 'haut' ? b.gain - a.gain : a.gain - b.gain)));
  const f = $derived.by(() => { const j = J.find((x) => x.nom === ouvert); return j ? fourchette(j.liste) : null; });
  $effect.pre(() => { V; n = 40; });
</script>

<div class="page">
  <Retour titre="Joueurs" />
  <section>
    <div class="outils"><input class="champ" type="search" placeholder="Parmi {nombre(J.length)} joueurs" aria-label="Chercher un joueur" bind:value={q} /><Segments nom="Ordre" options={[['paris', 'Plus joués'], ['haut', 'Meilleurs'], ['bas', 'Pires']]} valeur={ordre} changer={(v) => (ordre = v)} /></div>
    <ul>{#each V.slice(0, n) as j (j.nom)}<li class={j.circuit}><button type="button" class="rang" aria-expanded={ouvert === j.nom} onclick={() => (ouvert = ouvert === j.nom ? null : j.nom)}><i class="point"></i><span class="q">{j.nom}<small>{pluriel(j.paris, 'pari')}, {pluriel(j.gagnes, 'gagné')}</small></span><span class="g {ton(j.gain)}">{argent(j.gain)}</span></button>
      {#if ouvert === j.nom && f}<div transition:ouvrir><div class="detail"><p class="phrase">{argent(j.attendu)} attendus.{#if f.bas === null} Trop peu de matchs pour juger.{:else} Rendement {pourcent(j.roi)} <Fourchette roi={j.roi} bas={f.bas} haut={f.haut} attendu={j.roiAttendu} verdict={f.verdict} />{/if}</p>{#each [...j.liste].reverse() as o (o.rang)}<RangPari {o} jour sujet={false} />{/each}</div></div>{/if}</li>{:else}<li class="vide">Aucun joueur de ce nom.</li>{/each}</ul>
    <Suite reste={V.length - n} plus={() => (n += 40)} />
  </section>
</div>

<style> .outils { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; margin-bottom: 14px; } .champ { width: 280px; } .rang { grid-template-columns: 9px minmax(0, 1fr) 100px; font-size: 18px; } small { font-size: 15.500px; } .detail { padding: 8px 0 26px 27px; } .detail .phrase { margin-bottom: 8px; } @media (max-width: 900px) { .champ { width: 100%; } .detail { padding-left: 21px; } } </style>
