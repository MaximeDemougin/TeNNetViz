<script>
  // Ou l'on est : la saison, puis chaque cran descendu. Toucher un cran y remonte.
  import Deroulant from './Deroulant.svelte';
  import Icone from './Icone.svelte';
  import { etat } from '../lib/etat.svelte.js';
  import { date } from '../lib/format.js';
  const nom = (s) => (s === 'Toutes' ? 'Toutes les saisons' : `Saison ${s}`), n = $derived(etat.f.chemin.length), bout = $derived(etat.f.per && !etat.dernierJours(etat.f.per));
</script>

<div class={['chemin', { charge: etat.occupe }]}>
  {#if n}<button type="button" class="doux" onclick={() => etat.remonter(0)}>{nom(etat.saison)}</button>
  {:else}<Deroulant nom="Choisir une saison" valeur={etat.saison} options={[...(etat.suivi?.saisons ?? []), 'Toutes'].map((s) => [s, nom(s)])} changer={(s) => s !== etat.saison && etat.charger(s)}>{nom(etat.saison)}</Deroulant>{/if}
  {#each etat.f.chemin as c, i (c.dimension)}<span class="cran"><Icone nom="droite" taille={15} />{#if i === n - 1}<b class={c.nom} data-bout>{c.nom}</b><button type="button" class="x" aria-label="Retirer {c.nom}" onclick={() => etat.remonter(i)}><Icone nom="fermer" taille={12} /></button>{:else}<button type="button" class="doux" onclick={() => etat.remonter(i + 1)}>{c.nom}</button>{/if}</span>{/each}
  {#if bout}<span class="cran"><Icone nom="droite" taille={15} /><b>{etat.f.per[0] === etat.f.per[1] ? date(etat.f.per[0]) : `${date(etat.f.per[0])} au ${date(etat.f.per[1])}`}</b><button type="button" class="x" aria-label="Revoir toute la période" onclick={() => etat.choisirPeriode(null)}><Icone nom="fermer" taille={12} /></button></span>{/if}
</div>

<style>
  .chemin { display: flex; flex-wrap: wrap; align-items: center; gap: 0 9px; min-height: 44px; font-size: 19px; transition: opacity 0.3s; } .charge { opacity: 0.45; } .cran { display: inline-flex; align-items: center; gap: 9px; color: var(--e3); } button { min-height: 44px; } b { color: var(--c, var(--encre)); font-weight: 500; display: inline-block; white-space: nowrap; }
  .x { width: 26px; min-height: 26px; display: grid; place-items: center; border-radius: 50%; background: var(--leve2); color: var(--e2); transition: background 0.2s, color 0.2s; position: relative; } .x::after { content: ''; position: absolute; inset: -10px; } .x:hover { background: #343841; color: var(--encre); }
</style>
