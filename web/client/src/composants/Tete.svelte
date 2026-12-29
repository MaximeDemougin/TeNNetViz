<script>
  // Le titre, et l'essentiel des filtres. Ils valent pour toutes les pages d'analyse.
  import Emo from './Emo.svelte';
  import Deroulant from './Deroulant.svelte';
  import Filtrer from './Filtrer.svelte';
  import Poses from './Poses.svelte';
  import Segments from './Segments.svelte';
  import { ORDRES } from '../lib/calculs.js';
  import { etat } from '../lib/etat.svelte.js';
  let { titre = '', filtres = true } = $props();
  const nom = (s) => (s === 'Toutes' ? 'Toutes les saisons' : `Saison ${s}`), saisons = $derived([...(etat.suivi?.saisons ?? []), 'Toutes'].map((s) => [s, nom(s)]));
  const duree = $derived(etat.f.per ? (etat.dernierJours(etat.f.per) ?? 'libre') : 0);
  const changer = (s) => s !== etat.saison && etat.charger(s);
</script>

<div class={['haut', { charge: etat.occupe }]}>
  <h1>{#if titre}{titre}<Deroulant nom="Choisir une saison" classe="saison petite" fleche={15} valeur={etat.saison} options={saisons} {changer}>{etat.saison === 'Toutes' ? 'toutes saisons' : etat.saison}</Deroulant>{:else}<Deroulant nom="Choisir une saison" classe="saison" fleche={18} valeur={etat.saison} options={saisons} {changer}>{nom(etat.saison)}</Deroulant>{/if}</h1>
  {#if filtres}<div class="filtres" role="group" aria-label="Filtres">
    {#each ORDRES.Compétition as k (k)}<button type="button" class="p {k}" aria-pressed={etat.estFiltre('Compétition', k)} onclick={() => etat.basculer('Compétition', k)}><Emo de={k} />{k}</button>{/each}
    {#if etat.enCours}<Segments nom="Période" options={[[0, 'Tout'], [90, '90 j'], [30, '30 j'], [7, '7 j']]} valeur={duree} changer={(j) => etat.choisirPeriode(j ? etat.derniers(j) : null)} />{/if}
    <Filtrer sur={etat} liste={etat.paris} regles />
  </div>{/if}
</div>
{#if filtres}<Poses sur={etat} />{/if}

<style>
  .haut { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; min-height: 44px; transition: opacity 0.25s; } .charge { opacity: 0.55; } h1 { display: flex; align-items: center; gap: 12px; margin-right: auto; } h1 :global(.saison) { display: flex; align-items: center; gap: 9px; min-height: 40px; font: inherit; letter-spacing: inherit; } h1 :global(.petite) { font-size: 17px; font-weight: 400; color: var(--e2); } .filtres { display: flex; align-items: center; flex-wrap: wrap; justify-content: flex-end; gap: 4px; }
  @media (max-width: 900px) { h1 { width: 100%; } h1 :global(.saison) { min-height: 44px; } .filtres { flex-wrap: nowrap; justify-content: flex-start; overflow-x: auto; scrollbar-width: none; margin-inline: -16px; padding-inline: 16px; width: calc(100% + 32px); } .filtres :global(> *) { flex: none; } .filtres :global(.p) { height: 44px; } }
</style>
