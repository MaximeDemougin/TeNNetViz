<script>
  // Le detail par competition, surface, cote… Toucher une ligne filtre la page ;
  // la toucher encore l'enleve.
  import Note from './Note.svelte';
  import Onglets from './Onglets.svelte';
  import { MATCHS_MIN, regrouper } from '../lib/calculs.js';
  import { argent, etat, filtrer } from '../lib/etat.svelte.js';
  import { cote, nombre, pourcent, ton } from '../lib/format.js';
  const ONGLETS = [['Compétition', 'Compétition'], ['Surface', 'Surface'], ['Cote', 'Cote'], ['Marge', 'Marge'], ['Type de tournoi', 'Tournoi'], ['Tour', 'Tour'], ['Mois', 'Mois'], ['Semaine', 'Semaine'], ['Joueur', 'Joueur']], COURT = 8;
  const COLS = [['paris', 'Paris', (g) => nombre(g.paris)], ['taux', 'Gagnés', (g) => pourcent(g.taux, 0, false), '', 'large'], ['cote', 'Cote moy.', (g) => cote(g.cote), '', 'large'], ['mise', 'Mises', (g) => argent(g.mise, false, 0), 'a', 'moyen'], ['gain', 'Gains', (g) => argent(g.gain)], ['attendu', 'Attendu', (g) => argent(g.attendu), 'bleu', 'large'], ['roi', 'ROI', (g) => pourcent(g.roi)]];
  let dim = $state('Compétition'), tri = $state.raw(null), tout = $state(false);
  const G = $derived(regrouper(filtrer(etat.paris, etat.f, dim), dim)), L = $derived(tri ? [...G].sort((a, b) => ((a[tri[0]] ?? -1e9) - (b[tri[0]] ?? -1e9)) * tri[1]) : G), V = $derived(tout ? L : L.slice(0, COURT)), choix = $derived(etat.f.filtres[dim]);
  function ouvrir(k) { dim = k; tri = null; tout = false; }
</script>

<div class="ct">
  <Onglets nom="Découper par" options={ONGLETS} valeur={dim} changer={ouvrir} />
  <table><thead><tr><th>{dim}</th>{#each COLS as [k, t, , , cl] (k)}<th class={cl} aria-sort={tri?.[0] === k ? (tri[1] < 0 ? 'descending' : 'ascending') : undefined}><button type="button" onclick={() => (tri = tri?.[0] === k ? (tri[1] < 0 ? [k, 1] : null) : [k, -1])}>{t}</button></th>{/each}</tr></thead>
    <tbody>{#each V as g (g.nom)}<tr class={[dim === 'Compétition' ? g.nom : dim === 'Joueur' ? g.liste[0].circuit : 'seul', { hors: choix && !choix.includes(g.nom) }]} onclick={() => etat.basculer(dim, g.nom)}>
      <td><button type="button" class="nom" aria-pressed={etat.estFiltre(dim, g.nom)}>{g.nom}</button></td>
      {#each COLS as [k, , f, c, cl] (k)}<td class={[cl, k === 'gain' ? ton(g.gain) : c]}>{#if k === 'roi'}<Note v={g.roi} peu={g.paris < MATCHS_MIN} />{:else}{f(g)}{/if}</td>{/each}</tr>{:else}<tr class="seul"><td colspan="8" class="vide">Aucun pari réglé avec ces filtres.</td></tr>{/each}</tbody></table>
  {#if L.length > COURT}<button type="button" class="suite" onclick={() => (tout = !tout)}>{tout ? 'Réduire' : `Voir les ${L.length - COURT} autres`}</button>{/if}
</div>

<style>
  table { width: 100%; border-collapse: collapse; } th { padding: 0 10px; text-align: right; font-size: 13px; font-weight: 600; color: var(--e3); } th button { height: 32px; font-weight: 600; text-align: right; } th button:hover, th[aria-sort] { color: var(--encre); } th[aria-sort] button::after { content: ' ↓'; } th[aria-sort='ascending'] button::after { content: ' ↑'; }
  td { height: 43px; text-align: right; padding: 0 10px; font-weight: 600; border-top: 1px solid #20242d; white-space: nowrap; } th:first-child, td:first-child { text-align: left; padding-left: 18px; } th:last-child, td:last-child { padding-right: 18px; } .bleu { color: var(--bleu); } tbody tr:not(:has(.vide)) { cursor: pointer; transition: background 0.2s, opacity 0.3s; } tbody tr:hover { background: #1d212a; } .hors { opacity: 0.45; } .vide { text-align: left; font-weight: 500; }
  .nom { display: flex; align-items: center; gap: 10px; font-weight: 700; height: 43px; } .nom::before { content: ''; width: 4px; height: 20px; border-radius: 3px; background: var(--c); } .seul .nom::before { display: none; } .nom[aria-pressed='true']::after { content: ''; width: 7px; height: 7px; border-radius: 50%; background: var(--encre); }
  .suite { width: 100%; height: 44px; text-align: center; font-weight: 600; color: var(--e2); border-top: 1px solid #20242d; } .suite:hover { color: var(--encre); background: #1d212a; }
  @media (max-width: 1100px) and (min-width: 901px) { td, th { padding: 0 8px; } }
  @media (max-width: 760px) { .large { display: none; } } @media (max-width: 520px) { .moyen { display: none; } td, th { padding: 0 7px; } th:first-child, td:first-child { padding-left: 13px; max-width: 38vw; overflow: hidden; text-overflow: ellipsis; } th:last-child, td:last-child { padding-right: 13px; } th button { height: 40px; } td, .nom { height: 48px; } }
</style>
