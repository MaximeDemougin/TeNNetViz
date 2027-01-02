<script>
  // Les ordres poses chez OrbitX que personne n'a encore pris, pour les trois
  // comptes. Ils vivent quelques minutes : on relit toutes les dix secondes.
  import Emo from './Emo.svelte';
  import Table from './Table.svelte';
  import * as api from '../lib/api.js';
  import { etat, precis } from '../lib/etat.svelte.js';
  import { cote, pourcent } from '../lib/format.js';
  let d = $state.raw(null), erreur = $state('');
  $effect(() => {
    let fini = false, attente = 0;
    // L'un apres l'autre : un serveur lent n'en empile pas dix.
    async function lire() {
      if (!document.hidden) try { const r = await api.ordres(); if (fini) return; d = r; erreur = ''; } catch (x) { if (fini) return; erreur = x.message; }
      attente = setTimeout(lire, 10_000);
    }
    lire();
    return () => { fini = true; clearTimeout(attente); };
  });
  const L = $derived((d?.comptes ?? []).flatMap((c) => c.ordres.map((o) => ({ ...o, qui: c.nom })))), muets = $derived((d?.comptes ?? []).filter((c) => !c.lu)), derniers = $derived((d?.comptes ?? []).filter((c) => c.lu && c.dernier));
  const euros = (v) => (etat.unites ? '—' : precis(v, false));
  const colonnes = [{ cle: 'qui', nom: 'Compte', val: (o) => o.qui, ecrire: (o) => o.qui, gauche: true }, { cle: 'joueur', nom: 'Vente de', val: (o) => o.joueur, ecrire: (o) => o.joueur, gauche: true, fort: true }, { cle: 'adverse', nom: 'Contre', val: (o) => o.adverse, ecrire: (o) => o.adverse, gauche: true, large: true, ton: () => 'discret' }, { cle: 'prix', nom: 'Cote', val: (o) => o.prix, ecrire: (o) => cote(o.prix) }, { cle: 'mise', nom: 'À gagner', val: (o) => o.mise, ecrire: (o) => euros(o.mise), large: true }, { cle: 'risque', nom: 'Risque', val: (o) => o.risque, ecrire: (o) => euros(o.risque) }, { cle: 'pris', nom: 'Déjà pris', val: (o) => o.pris, ecrire: (o) => (o.pris ? pourcent(o.pris * 100, 0, false) : '—'), large: true }, { cle: 'pose', nom: 'Posé à', val: (o) => o.pose, ecrire: (o) => o.pose ?? '—', large: true }];
</script>

<div class="ct ordres">
  <header><h2><Emo de="Ordres de vente en attente" />Ordres de vente en attente{#if L.length}<small>{L.length}</small>{/if}</h2></header>
  {#if erreur}<p class="dit" role="alert">{erreur}</p>{:else if !d}<p class="dit">Lecture…</p>{:else}
    {#each muets as c (c.compte)}<p class="dit a">{c.nom} : {c.dit}</p>{/each}
    {#if L.length}<Table {colonnes} lignes={L} cle={(o) => o.qui + o.match + o.cote} nom="ordres" bulle={(o) => ({ titre: `Vente de ${o.joueur}`, sous: `contre ${o.adverse}`, lignes: [] })} />
    {:else if muets.length < d.comptes.length}<p class="dit">Aucun ordre en attente.{#if derniers.length}{' '}Derniers : {derniers.map((c) => `${c.nom}, ${c.dernier.joueur} à ${cote(c.dernier.prix)}, ${c.dernier.comment} à ${c.dernier.fin}`).join(' ; ')}.{/if}</p>{/if}{/if}
</div>

<style> .dit { padding: 0 var(--bord) 20px; color: var(--e2); } .dit.a { color: var(--ambre); } h2 small { margin-left: 9px; color: var(--e3); font-weight: 400; } @media (max-width: 900px) { .dit { padding-bottom: 16px; } } </style>
