<script>
  // Le titre, et tous les filtres sur une ligne. Ils valent pour toutes les pages d'analyse.
  import Deroulant from './Deroulant.svelte';
  import Icone from './Icone.svelte';
  import { ORDRES } from '../lib/calculs.js';
  import { etat } from '../lib/etat.svelte.js';
  import { date } from '../lib/format.js';
  let { titre = '' } = $props();
  const nom = (s) => (s === 'Toutes' ? 'Toutes les saisons' : `Saison ${s}`), saisons = $derived([...(etat.suivi?.saisons ?? []), 'Toutes'].map((s) => [s, nom(s)]));
  const duree = $derived(etat.f.per ? (etat.dernierJours(etat.f.per) ?? 'libre') : 0), F = $derived(etat.f.filtres), autres = $derived(Object.entries(F).filter(([k]) => !['Compétition', 'Surface', 'Cote'].includes(k)).flatMap(([k, l]) => l.map((n) => [k, n])));
  const libelle = (k) => (F[k] ? (F[k].length > 1 ? `${k} ${F[k].length}` : F[k][0]) : k), n = $derived(Object.values(F).flat().length + (etat.f.per ? 1 : 0));
  const changer = (s) => s !== etat.saison && etat.charger(s);
</script>

<div class={['haut', { charge: etat.occupe }]}>
  <h1>{#if titre}{titre}{:else}<Deroulant nom="Choisir une saison" classe="saison" fleche={18} valeur={etat.saison} options={saisons} {changer}>{nom(etat.saison)}</Deroulant>{/if}</h1>
  <div class="filtres" role="group" aria-label="Filtres">
    {#if n > 1 || autres.length}<button type="button" class="p doux" onclick={() => etat.effacer()}>Effacer</button>{/if}
    {#if duree === 'libre'}<button type="button" class="p on" aria-label="Retirer la période" onclick={() => etat.choisirPeriode(null)}>{etat.f.per[0] === etat.f.per[1] ? date(etat.f.per[0]) : `${date(etat.f.per[0])} au ${date(etat.f.per[1])}`}<Icone nom="fermer" taille={11} trait={2.4} /></button>{/if}
    {#each autres as [k, x] (k + x)}<button type="button" class="p on" aria-label="Retirer {x}" onclick={() => etat.basculer(k, x)}>{x}<Icone nom="fermer" taille={11} trait={2.4} /></button>{/each}
    {#if titre}<Deroulant nom="Choisir une saison" classe="p" fleche={14} valeur={etat.saison} options={saisons} {changer}>{nom(etat.saison)}</Deroulant><span class="sep"></span>{/if}
    {#if etat.enCours}{#each [[0, 'Tout'], [90, '90 j'], [30, '30 j'], [7, '7 j']] as [j, t] (j)}<button type="button" class="p" aria-pressed={duree === j} onclick={() => etat.choisirPeriode(j ? etat.derniers(j) : null)}>{t}</button>{/each}<span class="sep"></span>{/if}
    {#each ORDRES.Compétition as k (k)}<button type="button" class="p {k}" aria-pressed={etat.estFiltre('Compétition', k)} onclick={() => etat.basculer('Compétition', k)}><i></i>{k}</button>{/each}<span class="sep"></span>
    {#each ['Surface', 'Cote'] as k (k)}<Deroulant nom={k} classe={F[k] ? 'p on' : 'p'} fleche={14} valeur={F[k]?.length === 1 ? F[k][0] : F[k] ? null : ''} options={[['', k === 'Cote' ? 'Toutes les cotes' : 'Toutes les surfaces'], ...ORDRES[k].map((x) => [x, x])]} changer={(v) => etat.poser(k, v ? [v] : [])}>{libelle(k)}</Deroulant>{/each}
  </div>
</div>

<style>
  .haut { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; transition: opacity 0.25s; } .charge { opacity: 0.55; } h1 { margin-right: auto; } h1 :global(.saison) { display: flex; align-items: center; gap: 8px; min-height: 36px; font: inherit; letter-spacing: inherit; } .filtres { display: flex; align-items: center; flex-wrap: wrap; justify-content: flex-end; gap: 8px; } .doux { background: none; padding: 0 8px; } .sep { width: 1px; height: 20px; background: var(--trait); margin: 0 4px; }
  @media (max-width: 900px) { h1 { width: 100%; } h1 :global(.saison) { min-height: 44px; } .filtres { flex-wrap: nowrap; justify-content: flex-start; overflow-x: auto; scrollbar-width: none; margin-inline: -14px; padding-inline: 14px; width: calc(100% + 28px); max-width: none; } .filtres :global(.p) { height: 42px; flex: none; } .filtres :global(.d) { flex: none; position: static; } .filtres :global(ul) { position: fixed; inset: auto 14px calc(76px + env(safe-area-inset-bottom)); top: auto; } }
</style>
