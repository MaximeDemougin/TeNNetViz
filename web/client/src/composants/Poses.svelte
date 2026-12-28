<script>
  // Les filtres poses depuis le volet, sur leur propre ligne : on en retire un, ou tous.
  import Icone from './Icone.svelte';
  import { cote, date, nombre } from '../lib/format.js';
  import { etat } from '../lib/etat.svelte.js';
  let { sur } = $props();
  const ecrit = { cote, marge: (v) => nombre(v, Number.isInteger(v) ? 0 : 1), mise: (v) => nombre(v, Number.isInteger(v) ? 0 : 2) }, unite = { cote: '', marge: ' %', mise: ' €' }, mot = { cote: 'Cote', marge: 'Marge', mise: 'Mise' };
  const dire = (k, [a, b]) => `${mot[k]} ${a === null ? `jusqu’à ${ecrit[k](b)}` : b === null ? `dès ${ecrit[k](a)}` : a === b ? ecrit[k](a) : `${ecrit[k](a)} à ${ecrit[k](b)}`}${unite[k]}`;
  const L = $derived([...(sur.f.per && !(sur === etat && etat.dernierJours(sur.f.per)) ? [{ t: sur.f.per[0] === sur.f.per[1] ? date(sur.f.per[0]) : `${date(sur.f.per[0])} au ${date(sur.f.per[1])}`, nom: 'la période', oter: () => sur.choisirPeriode(null) }] : []), ...Object.entries(sur.f.filtres).filter(([k]) => k !== 'Compétition').flatMap(([k, l]) => l.map((x) => ({ t: x, nom: x, oter: () => sur.basculer(k, x) }))), ...Object.entries(sur.f.bornes).filter(([k]) => k !== 'mise' || !etat.unites).map(([k, b]) => ({ t: dire(k, b), nom: mot[k].toLowerCase(), oter: () => sur.borner(k, null) }))]);
  const plus = $derived(L.length + (sur.f.filtres.Compétition?.length ?? 0) + (sur.f.per ? 1 : 0) > (L[0]?.nom === 'la période' ? 2 : 1));
</script>

{#if L.length}<div class="poses" role="group" aria-label="Filtres posés">{#each L as p (p.t)}<button type="button" class="p" aria-label="Retirer {p.nom}" onclick={p.oter}>{p.t}<Icone nom="fermer" taille={11} trait={2.4} /></button>{/each}{#if plus}<button type="button" class="doux" onclick={() => sur.effacer()}>Tout effacer</button>{/if}</div>{/if}

<style>
  .poses { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin-top: -8px; } .p { height: 36px; background: rgb(46 189 150 / 0.14); color: #7fe0c4; } .p:hover { background: rgb(46 189 150 / 0.24); } .doux { min-height: 36px; padding: 0 10px; } @media (max-width: 900px) { .poses { margin-top: 0; } .p, .doux { height: 44px; } }
</style>
