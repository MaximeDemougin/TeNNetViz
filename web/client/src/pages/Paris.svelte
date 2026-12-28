<script>
  // Tous les paris regles, jour apres jour ; ou croises deux a deux.
  import Croise from '../composants/Croise.svelte';
  import FicheCorps from '../composants/FicheCorps.svelte';
  import Note from '../composants/Note.svelte';
  import Onglets from '../composants/Onglets.svelte';
  import Ressort from '../composants/Ressort.svelte';
  import Segments from '../composants/Segments.svelte';
  import Table from '../composants/Table.svelte';
  import Tete from '../composants/Tete.svelte';
  import { synthese } from '../lib/calculs.js';
  import { large } from '../lib/ecran.svelte.js';
  import { argent, chercher, etat, precis } from '../lib/etat.svelte.js';
  import { JOUR, MOIS_LONGS, cote, heure, pluriel, pourcent, ton } from '../lib/format.js';
  import { setsDuPari } from '../lib/paris.js';
  let vue = $state('liste'), q = $state(''), issue = $state('tous'), voulu = $state(null), tri = $state.raw(null);
  const trouves = $derived(chercher(etat.retenus, q).filter((o) => issue === 'tous' || (issue === 'gagnes') === o.gain > 0)), L = $derived([...trouves].reverse()), s = $derived(synthese(trouves)), choisi = $derived(L.find((o) => o.rang === voulu) ?? L[0]);
  const parJour = $derived.by(() => { const M = new Map(); for (const o of trouves) M.set(o.jour, (M.get(o.jour) ?? 0) + o.gain); return M; });
  const long = (j) => { const x = new Date(j * JOUR); return `${x.getUTCDate()} ${MOIS_LONGS[x.getUTCMonth()]}${etat.saison === 'Toutes' ? ` ${x.getUTCFullYear()}` : ''}`; };
  function garder(cases) { etat.aller({ per: etat.f.per, filtres: { ...etat.f.filtres, ...Object.fromEntries(cases.map(([k, n]) => [k, [n]])) } }); vue = 'liste'; }
  const colonnes = [{ cle: 'h', nom: 'Heure', val: (o) => o.t, ecrire: (o) => heure(o.t), gauche: true, ton: () => 'discret' }, { cle: 'match', nom: 'Match', val: (o) => o.joueur, dessin: true, gauche: true }, { cle: 'ou', nom: 'Tournoi', val: (o) => o.tournoi, dessin: true, gauche: true, classe: 'large' }, { cle: 'cote', nom: 'Cote', val: (o) => o.cote, ecrire: (o) => cote(o.cote), classe: 'large' }, { cle: 'juste', nom: 'Prédiction', val: (o) => o.juste, ecrire: (o) => cote(o.juste), classe: 'serre' },
    { cle: 'marge', nom: 'Marge', val: (o) => o.marge, dessin: true, classe: 'large' }, { cle: 'mise', nom: 'Mise', val: (o) => o.mise, ecrire: (o) => precis(o.mise, false), ton: () => 'a', classe: 'large' }, { cle: 'gain', nom: 'Gain', val: (o) => o.gain, ecrire: (o) => precis(o.gain), ton: (o) => ton(o.gain), fort: true }];
</script>

{#snippet dessin(k, o, S = k === 'match' ? setsDuPari(o) : null)}
  {#if k === 'match'}<span class="duo"><span class="deuxl"><span class={['moi', { perdu: o.gain < 0 }]}><b>{o.joueur}</b></span><span class={{ gagne: o.gain < 0 }}><b>{o.adverse}</b></span></span>{#if S}<span class="sets2">{#each [0, 1] as i (i)}<span>{#each S as x, z (z)}<b class={{ w: x[i] > x[1 - i] }}>{x[i]}</b>{/each}</span>{/each}</span>{:else}<small>{o.score}</small>{/if}</span>
  {:else if k === 'ou'}<span class="deuxl"><span class="plein"><b>{o.tournoi}</b></span><span><b class="c ci">{o.circuit}</b><b>{[o.tour, o.surface].filter(Boolean).join(', ')}</b></span></span>
  {:else}<Note v={o.marge} vert={2} />{/if}
{/snippet}
{#snippet entete(o)}<p class="jour"><b>{long(o.jour)}</b><b class={ton(parJour.get(o.jour))}>{precis(parJour.get(o.jour))}</b></p>{/snippet}

<div class="tout">
  <Tete titre="Historique" />
  <div class={{ avec: vue === 'liste' }}><div class="ct"><Onglets nom="Vue" options={[['liste', 'Pari par pari'], ['croise', 'Tableau croisé'], ['ressort', 'Ce qui ressort']]} valeur={vue} changer={(v) => (vue = v)} />
      {#if vue === 'liste'}<header><p class="bilan">{pluriel(s.paris, 'pari')}, <b class={ton(s.gain)}>{argent(s.gain)}</b>{#if s.paris >= 30}, ROI <b class={ton(s.roi)}>{pourcent(s.roi)}</b>{/if}</p><input class="champ" type="search" placeholder="Joueur, tournoi, score" aria-label="Chercher dans les paris" bind:value={q} /><Segments nom="Issue" options={[['tous', 'Tous'], ['gagnes', 'Gagnés'], ['perdus', 'Perdus']]} valeur={issue} changer={(v) => (issue = v)} /></header>
        <Table {colonnes} lignes={L} cle={(o) => o.rang} {dessin} {entete} groupe={(o) => o.jour} titre="Paris réglés" bind:tri clic={(o) => (large.current ? (voulu = o.rang) : (etat.fiche = o))} choisi={(o) => large.current && o === choisi} teinter={(o) => o.circuit} pas={60} vide="Aucun pari ne correspond." />
      {:else if vue === 'croise'}<Croise paris={etat.retenus} {garder} />{:else}<Ressort paris={etat.retenus} {garder} />{/if}</div>
    {#if vue === 'liste' && large.current && choisi}<aside class="ct panneau" aria-label="Le pari choisi"><FicheCorps sujet={choisi} /></aside>{/if}</div>
</div>

<style>
  .bilan { margin-right: auto; color: var(--e2); } header .champ { width: 180px; } .jour { display: flex; justify-content: space-between; padding: 10px 18px; } .duo { display: flex; align-items: center; justify-content: space-between; gap: 14px; } .plein { color: var(--encre) !important; } .plein + span { font-size: 13.500px; } .ci { flex: none; } :global(td:has(.deuxl)) { height: 54px; }
  @media (max-width: 900px) { .jour { padding-inline: 14px; } .bilan { width: 100%; } }
</style>
