<script>
  // Le detail par competition, surface, cote… Toucher une ligne filtre la page ;
  // la toucher encore l'enleve.
  import { MATCHS_MIN, regrouper } from '../lib/calculs.js';
  import { argent, etat, filtrer } from '../lib/etat.svelte.js';
  import { cote, nombre, pourcent, ton } from '../lib/format.js';
  const ONGLETS = [['Compétition', 'Compétition'], ['Surface', 'Surface'], ['Cote', 'Cote'], ['Marge', 'Marge'], ['Type de tournoi', 'Tournoi'], ['Tour', 'Tour'], ['Mois', 'Mois'], ['Semaine', 'Semaine'], ['Joueur', 'Joueur']], COURT = 8;
  const COLS = [['paris', 'Paris', (g) => nombre(g.paris)], ['taux', 'Gagnés', (g) => pourcent(g.taux, 0, false), '', 'large'], ['cote', 'Cote moy.', (g) => cote(g.cote), '', 'large'], ['mise', 'Mises', (g) => argent(g.mise, false, 0), 'a', 'moyen'], ['gain', 'Gains', (g) => argent(g.gain)], ['attendu', 'Attendu', (g) => argent(g.attendu), 'bleu', 'large'], ['roi', 'ROI', (g) => pourcent(g.roi)]];
  let dim = $state('Compétition'), tri = $state.raw(null), tout = $state(false), barre = $state(), trait = $state.raw(null);
  const G = $derived(regrouper(filtrer(etat.paris, etat.f, dim), dim)), L = $derived(tri ? [...G].sort((a, b) => ((a[tri[0]] ?? -1e9) - (b[tri[0]] ?? -1e9)) * tri[1]) : G), V = $derived(tout ? L : L.slice(0, COURT)), choix = $derived(etat.f.filtres[dim]);
  const couleur = (v) => (v >= 10 ? 'var(--violet)' : v >= 5 ? 'var(--vert)' : v >= 0 ? '#f5c451' : 'var(--rouge)');
  $effect(() => { const m = () => { const b = barre?.querySelector('[aria-selected=true]'); trait = b && { x: b.offsetLeft, l: b.offsetWidth }; }; dim; m(); const o = new ResizeObserver(m); o.observe(barre); document.fonts?.ready.then(m); return () => o.disconnect(); });
  function ouvrir(k) { dim = k; tri = null; tout = false; }
  function clavier(e) { const p = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (!p) return; e.preventDefault(); const k = (ONGLETS.findIndex(([d]) => d === dim) + p + ONGLETS.length) % ONGLETS.length; ouvrir(ONGLETS[k][0]); barre.querySelectorAll('button')[k].focus(); }
</script>

<div class="ct">
  <div class="onglets" role="tablist" aria-label="Découper par" tabindex="-1" bind:this={barre} onkeydown={clavier}>{#each ONGLETS as [k, t] (k)}<button type="button" role="tab" aria-selected={k === dim} tabindex={k === dim ? 0 : -1} onclick={() => ouvrir(k)}>{t}</button>{/each}{#if trait}<i style:transform="translateX({trait.x}px)" style:width="{trait.l}px"></i>{/if}</div>
  <table><thead><tr><th>{dim}</th>{#each COLS as [k, t, , , cl] (k)}<th class={cl} aria-sort={tri?.[0] === k ? (tri[1] < 0 ? 'descending' : 'ascending') : undefined}><button type="button" onclick={() => (tri = tri?.[0] === k ? (tri[1] < 0 ? [k, 1] : null) : [k, -1])}>{t}</button></th>{/each}</tr></thead>
    <tbody>{#each V as g (g.nom)}<tr class={[dim === 'Compétition' ? g.nom : dim === 'Joueur' ? g.liste[0].circuit : 'seul', { hors: choix && !choix.includes(g.nom) }]} onclick={() => etat.basculer(dim, g.nom)}>
      <td><button type="button" class="nom" aria-pressed={etat.estFiltre(dim, g.nom)}>{g.nom}</button></td>
      {#each COLS as [k, , f, c, cl] (k)}<td class={[cl, k === 'gain' ? ton(g.gain) : c]}>{#if k === 'roi'}<span class={['note', { peu: g.paris < MATCHS_MIN }]} style:--n={couleur(g.roi)} title={g.paris < MATCHS_MIN ? 'Trop peu de paris pour juger' : undefined}>{f(g)}</span>{:else}{f(g)}{/if}</td>{/each}</tr>{:else}<tr class="seul"><td colspan="8" class="vide">Aucun pari réglé avec ces filtres.</td></tr>{/each}</tbody></table>
  {#if L.length > COURT}<button type="button" class="suite" onclick={() => (tout = !tout)}>{tout ? 'Réduire' : `Voir les ${L.length - COURT} autres`}</button>{/if}
</div>

<style>
  .onglets { position: relative; display: flex; gap: 22px; padding: 0 18px; border-bottom: 1px solid var(--trait); overflow-x: auto; scrollbar-width: none; } .onglets button { flex: none; height: 44px; font-weight: 600; color: var(--e2); white-space: nowrap; transition: color 0.2s; } .onglets button:hover, [aria-selected='true'] { color: var(--encre) !important; } .onglets i { position: absolute; left: 0; bottom: 0; height: 3px; background: var(--vert); transition: transform 0.4s var(--souple), width 0.4s var(--souple); }
  table { width: 100%; border-collapse: collapse; } th { padding: 0 10px; text-align: right; font-size: 13px; font-weight: 600; color: var(--e3); } th button { height: 32px; font-weight: 600; text-align: right; } th button:hover, th[aria-sort] { color: var(--encre); } th[aria-sort] button::after { content: ' ↓'; } th[aria-sort='ascending'] button::after { content: ' ↑'; }
  td { height: 43px; text-align: right; padding: 0 10px; font-weight: 600; border-top: 1px solid #20242d; white-space: nowrap; } th:first-child, td:first-child { text-align: left; padding-left: 18px; } th:last-child, td:last-child { padding-right: 18px; } .bleu { color: var(--bleu); } tbody tr:not(:has(.vide)) { cursor: pointer; transition: background 0.2s, opacity 0.3s; } tbody tr:hover { background: #1d212a; } .hors { opacity: 0.45; } .vide { text-align: left; font-weight: 500; }
  .nom { display: flex; align-items: center; gap: 10px; font-weight: 700; height: 43px; } .nom::before { content: ''; width: 4px; height: 20px; border-radius: 3px; background: var(--c); } .seul .nom::before { display: none; } .nom[aria-pressed='true']::after { content: ''; width: 7px; height: 7px; border-radius: 50%; background: var(--encre); }
  .note { display: inline-block; min-width: 54px; text-align: center; border-radius: 7px; padding: 3px 7px; font-weight: 700; font-size: 14px; line-height: 1.3; color: #0c0e12; background: var(--n); } .peu { background: var(--leve); color: var(--e2); font-weight: 600; } .suite { width: 100%; height: 44px; text-align: center; font-weight: 600; color: var(--e2); border-top: 1px solid #20242d; } .suite:hover { color: var(--encre); background: #1d212a; }
  @media (max-width: 1100px) and (min-width: 901px) { td, th { padding: 0 8px; } }
  @media (max-width: 760px) { .large { display: none; } } @media (max-width: 520px) { .moyen { display: none; } td, th { padding: 0 7px; } th:first-child, td:first-child { padding-left: 13px; max-width: 38vw; overflow: hidden; text-overflow: ellipsis; } th:last-child, td:last-child { padding-right: 13px; } th button { height: 40px; } td, .nom { height: 48px; } }
</style>
