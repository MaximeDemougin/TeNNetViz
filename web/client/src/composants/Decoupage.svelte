<script>
  // Le detail par groupe. Survoler une ligne pose sa courbe sur la grande ; la
  // toucher filtre la page, la toucher encore l'enleve.
  import Emo from './Emo.svelte';
  import Deroulant from './Deroulant.svelte';
  import Forme from './Forme.svelte';
  import Note from './Note.svelte';
  import Part from './Part.svelte';
  import Onglets from './Onglets.svelte';
  import Table from './Table.svelte';
  import { MATCHS_MIN, regrouper } from '../lib/calculs.js';
  import { argent, etat, filtrer } from '../lib/etat.svelte.js';
  import { cote, nombre, pluriel, pourcent, ton } from '../lib/format.js';
  const VUS = [['Compétition', 'Compétition'], ['Surface', 'Surface'], ['Cote', 'Cote'], ['Mois', 'Mois'], ['Joueur', 'Joueur']], AUTRES = [['Marge', 'Marge'], ['Nom du tournoi', 'Tournoi'], ['Catégorie', 'Catégorie'], ['Tour', 'Tour'], ['Semaine', 'Semaine'], ['Jour de la semaine', 'Jour']];
  let dim = $state('Compétition'), tri = $state.raw(null);
  const G = $derived(regrouper(filtrer(etat.paris, etat.f, dim), dim)), autre = $derived(AUTRES.find(([k]) => k === dim)), choix = $derived(etat.f.filtres[dim]);
  const colonnes = [{ cle: 'nom', nom: '', dessin: true, gauche: true }, { cle: 'forme', nom: 'Derniers paris', dessin: true, gauche: true, large: true }, { cle: 'taux', nom: 'Gagnés', val: (g) => g.taux, ecrire: (g) => pourcent(g.taux, 0, false), plus: true }, { cle: 'cote', nom: 'Cote moyenne', val: (g) => g.cote, ecrire: (g) => cote(g.cote), plus: true }, { cle: 'mise', nom: 'Mises', val: (g) => g.mise, ecrire: (g) => argent(g.mise, false, 0), plus: true }, { cle: 'attendu', nom: 'Attendu', val: (g) => g.attendu, ecrire: (g) => argent(g.attendu), plus: true }, { cle: 'gain', nom: 'Gains', val: (g) => g.gain, dessin: true }, { cle: 'roi', nom: 'ROI', val: (g) => g.roi, dessin: true }];
  const plus = $derived(G.reduce((m, g) => Math.max(m, Math.abs(g.gain)), 0));
  function ouvrir(k) { dim = k; tri = null; }
</script>

{#snippet dessin(k, g)}{#if k === 'nom'}<span class={['nom', { off: choix && !choix.includes(g.nom), on: choix?.includes(g.nom) }]}><b><Emo de={g.nom} />{g.nom}</b><small>{pluriel(g.paris, 'pari')}</small></span>{:else if k === 'gain'}<Part v={g.gain} max={plus} />{:else if k === 'forme'}<Forme paris={g.liste} />{:else}<Note v={g.roi} peu={g.paris < MATCHS_MIN} />{/if}{/snippet}

<div class="ct">
  <div class="tete"><Onglets nom="Découper par" options={VUS} valeur={dim} changer={ouvrir} /><Deroulant nom="Autres découpages" classe={autre ? 'pp on2' : 'pp'} fleche={14} valeur={dim} options={AUTRES} changer={ouvrir}>{autre?.[1] ?? 'Autres'}</Deroulant></div>
  <Table {colonnes} lignes={G} cle={(g) => g.nom} {dessin} nom="groupes" titre="Le détail par {dim.toLowerCase()}" pas={6} auto={false} bind:tri clic={(g) => etat.basculer(dim, g.nom)} choisi={(g) => etat.estFiltre(dim, g.nom)} teinter={(g) => (dim === 'Compétition' ? g.nom : dim === 'Joueur' ? g.liste[0].circuit : '')} bulle={(g) => ({ titre: g.nom, sous: g.paris < MATCHS_MIN ? 'trop peu de paris pour juger' : '' })} entrer={(g) => (etat.vise = { dimension: dim, nom: g.nom })} sortir={() => (etat.vise = null)} vide="Aucun pari réglé avec ces filtres." />
</div>

<style>
  .ct { overflow: visible; } .tete { display: flex; align-items: center; justify-content: space-between; padding: 8px 18px 0 0; } :global(.on2) { background: var(--leve); color: var(--encre) !important; } .nom { display: grid; transition: opacity 0.2s; } .nom b { color: var(--c, var(--encre)); font-size: 17px; overflow: hidden; text-overflow: ellipsis; } .off { opacity: 0.45; }
</style>
