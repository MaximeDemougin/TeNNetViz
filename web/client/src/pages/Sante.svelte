<script>
  import Icone from '../composants/Icone.svelte';
  import Tableau from '../composants/Tableau.svelte';
  import * as api from '../lib/api.js';
  import { sansAccents } from '../lib/calculs.js';
  import { etat } from '../lib/etat.svelte.js';
  import { instant, nombre, pluriel, quand } from '../lib/format.js';
  let s = $state.raw(null), c = $state.raw(null), erreur = $state(''), q = $state(''), vus = $state('jamais'), tri = $state.raw(null);
  const debut = $derived(`${/^\d+$/.test(etat.saison) ? etat.saison : new Date(etat.maintenant).getUTCFullYear()}-01-01`);
  $effect(() => { etat.suivi; api.sante().then((r) => (s = r)).catch((x) => (erreur = x.message)); });
  $effect(() => { const d = debut; c = null; api.couverture(d).then((r) => d === debut && (c = r)).catch((x) => (erreur = x.message)); });
  const J = $derived(c?.joueurs ?? []), total = $derived(J.reduce((a, j) => a + j.matchs, 0)), trouves = $derived(J.reduce((a, j) => a + j.trouves, 0)), jamais = $derived(J.filter((j) => !j.trouves)), partiels = $derived(J.filter((j) => j.trouves && j.trouves < j.matchs));
  const V = $derived((vus === 'jamais' ? jamais : partiels).filter((j) => sansAccents(j.joueur).includes(sansAccents(q.trim()))).sort((a, b) => b.matchs - b.trouves - (a.matchs - a.trouves)));
  const heure = (x) => quand(instant(x.quand), etat.maintenant), base = [{ cle: 'quand', nom: 'Heure', val: (x) => x.quand, ecrire: heure, gauche: true }, { cle: 'match', nom: 'Match', val: (x) => x.match, ecrire: (x) => x.match, gauche: true, fort: true }, { cle: 'circuit', nom: 'Compétition', val: (x) => x.circuit, ecrire: (x) => x.circuit, ton: () => 'c', gauche: true, large: true }];
  const cj = [{ cle: 'joueur', nom: 'Joueur', val: (j) => j.joueur, ecrire: (j) => j.joueur, gauche: true, fort: true }, { cle: 'circuit', nom: 'Compétition', val: (j) => j.circuit, ecrire: (j) => j.circuit, ton: () => 'c', gauche: true, large: true }, { cle: 'matchs', nom: 'Matchs', val: (j) => j.matchs, ecrire: (j) => nombre(j.matchs) }, { cle: 'manques', nom: 'Manqués', val: (j) => j.matchs - j.trouves, ecrire: (j) => nombre(j.matchs - j.trouves), fort: true }];
</script>

<div class="page">
  <h1>Santé des machines</h1>
  {#if erreur}<p class="vide" role="alert">{erreur}</p>{/if}
  <section><h2>État général</h2><ul class="boite">{#each etat.suivi.points as p (p.titre)}<li class={p.niveau}><Icone nom={p.niveau === 'ok' ? 'ok' : 'alerte'} taille={19} /><span><b>{p.titre}</b>{#if p.detail && !(etat.unites && p.detail.includes('€'))}<small>{p.detail}</small>{/if}</span></li>{/each}</ul></section>
  <section class="deux">
    <div><h2>Matchs passés, pas encore réglés</h2>{#if s}<Tableau colonnes={[...base, { cle: 'heures', nom: 'Attente', val: (x) => x.heures, ecrire: (x) => `${nombre(x.heures)} h`, ton: (x) => (x.heures > 24 ? 'r' : 'a') }]} lignes={s.retards} cle={(x) => x.id} teinter={(x) => x.circuit} vide="Aucun match en retard." />{/if}</div>
    <div><h2>Dans l'heure, sans marché OrbitX</h2>{#if s}{#if s.orphelins === null}<p class="vide">Illisible pour l'instant.</p>{:else}<Tableau colonnes={[...base, { cle: 'tournoi', nom: 'Tournoi', val: (x) => x.tournoi, ecrire: (x) => x.tournoi, gauche: true, large: true }]} lignes={s.orphelins} cle={(x) => x.id} teinter={(x) => x.circuit} vide="Tous les matchs de l'heure ont leur marché." />{/if}{/if}</div></section>
  <section><h2>Joueurs que la recherche OrbitX trouve mal</h2>
    {#if c}<p class="phrase">Depuis janvier, <b>{total ? nombre((trouves / total) * 100, 1) : '—'} %</b> des matchs ont été trouvés, comptés par joueur. {pluriel(c.hors_perimetre, 'match')} ne {c.hors_perimetre > 1 ? 'comptent' : 'compte'} pas : pas de cote, pas de prédiction, ou trop loin dans le temps. Un joueur absent est le plus souvent écrit autrement sur OrbitX.</p>
      <div class="ligne ch"><div class="puces"><button type="button" aria-pressed={vus === 'jamais'} onclick={() => (vus = 'jamais')}>Jamais trouvés {jamais.length}</button><button type="button" aria-pressed={vus === 'partiels'} onclick={() => (vus = 'partiels')}>Trouvés en partie {partiels.length}</button></div><input class="champ" type="search" placeholder="Chercher un joueur" aria-label="Chercher un joueur" bind:value={q} /></div>
      <Tableau colonnes={cj} lignes={V} cle={(j) => j.joueur + j.circuit} bind:tri teinter={(j) => j.circuit} pas={15} vide="Aucun joueur ici." />{:else if !erreur}<p class="vide">Lecture…</p>{/if}</section>
</div>

<style> h2 { margin-bottom: 12px; } ul { padding: 4px 18px; } li { display: flex; gap: 13px; padding: 11px 0; border-top: 1px solid var(--trait); } li:first-child { border: 0; } li span { display: grid; } li small { font-size: 15px; } .ok :global(svg) { color: var(--vert); } .surveiller :global(svg) { color: var(--ambre); } .agir :global(svg) { color: var(--rouge); } .agir b { color: #f47a79; } .ch { margin: 14px 0 12px; } </style>
