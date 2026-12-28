<script>
  import Exporter from '../composants/Exporter.svelte';
  import Tableau from '../composants/Tableau.svelte';
  import { synthese } from '../lib/calculs.js';
  import { argent, chercher, etat, precis } from '../lib/etat.svelte.js';
  import { cote, date, heure, nombre, pluriel, pourcent, ton } from '../lib/format.js';
  let q = $state(''), issue = $state(''), tri = $state.raw(null);
  const trouves = $derived(chercher(etat.retenus, q).filter((o) => !issue || (issue === 'gagnes') === o.gain > 0)), d = $derived([...trouves].reverse()), s = $derived(synthese(trouves));
  const colonnes = [{ cle: 't', nom: 'Date', val: (o) => o.t, ecrire: (o) => date(o.jour, etat.saison === 'Toutes'), sous: (o) => heure(o.t), sousLarge: true, gauche: true }, { cle: 'joueur', nom: 'Pari', val: (o) => o.joueur, ecrire: (o) => o.joueur, sous: (o) => `contre ${o.adverse}`, gauche: true, fort: true }, { cle: 'circuit', nom: 'Compétition', val: (o) => o.circuit, ecrire: (o) => o.circuit, ton: () => 'c', gauche: true, large: true }, { cle: 'tournoi', nom: 'Tournoi', val: (o) => o.tournoi, ecrire: (o) => o.tournoi, gauche: true, large: true }, { cle: 'surface', nom: 'Surface', val: (o) => o.surface, ecrire: (o) => o.surface, gauche: true, large: true, moyen: true }, { cle: 'score', nom: 'Score', val: (o) => o.score, ecrire: (o) => o.score, gauche: true, large: true },
    { cle: 'cote', nom: 'Cote', val: (o) => o.cote, ecrire: (o) => cote(o.cote), large: true }, { cle: 'marge', nom: 'Marge', val: (o) => o.marge, ecrire: (o) => pourcent(o.marge), ton: () => 'b', large: true }, { cle: 'mise', nom: 'Mise', val: (o) => o.mise, ecrire: (o) => precis(o.mise, false), ton: () => 'a', large: true }, { cle: 'gain', nom: 'Gain', val: (o) => o.gain, ecrire: (o) => precis(o.gain), ton: (o) => ton(o.gain), fort: true }];
</script>

<div class="page">
  <h1>Historique</h1>
  <section>
    <div class="ligne barre"><input class="champ" type="search" placeholder="Joueur, tournoi, score" aria-label="Chercher dans les paris" bind:value={q} />
      <div class="puces">{#each [['gagnes', 'Gagnés'], ['perdus', 'Perdus']] as [v, n] (v)}<button type="button" aria-pressed={issue === v} onclick={() => (issue = issue === v ? '' : v)}>{n}</button>{/each}</div>
      <p>{pluriel(s.paris, 'pari')}, {argent(s.mise, false, 0)} misés, <b class={ton(s.gain)}>{argent(s.gain)}</b>{#if s.paris >= 30}, ROI <b class={ton(s.roi)}>{pourcent(s.roi)}</b>{:else if s.paris}, {nombre(s.gagnes)} gagnés{/if}</p><span class="fin"><Exporter paris={trouves} /></span></div>
    <Tableau {colonnes} lignes={d} cle={(o) => o.rang} bind:tri titre="Tous les paris réglés" clic={(o) => (etat.fiche = o)} choisi={(o) => etat.fiche === o} teinter={(o) => o.circuit} pas={60} vide="Aucun pari ne correspond." />
  </section>
</div>

<style> .barre { margin-bottom: 14px; } .champ { width: 250px; } .barre p { color: var(--e2); } .fin { margin-left: auto; } @media (max-width: 900px) { .champ { width: 100%; } } </style>
