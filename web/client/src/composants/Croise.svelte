<script>
  // Le tableau croise : deux decoupages a la fois. Toucher une case garde ces
  // paris-la, pour les lire un par un.
  import Deroulant from './Deroulant.svelte';
  import { MATCHS_MIN, croiser, regrouper, synthese } from '../lib/calculs.js';
  import { argent, etat } from '../lib/etat.svelte.js';
  import { nombre, pourcent } from '../lib/format.js';
  let { paris, garder } = $props();
  const D = ['Compétition', 'Surface', 'Cote', 'Marge', 'Type de tournoi', 'Tour', 'Mois', 'Jour de la semaine'], NOM = (k) => (k === 'Type de tournoi' ? 'Tournoi' : k);
  const MES = { gain: ['Gains', (g) => argent(g.gain), (g) => g.gain], roi: ['ROI', (g) => pourcent(g.roi), (g) => g.roi], ecart: ['Écart à l’attendu', (g) => argent(g.gain - g.attendu), (g) => g.gain - g.attendu], paris: ['Nombre de paris', (g) => nombre(g.paris), (g) => g.paris], taux: ['Paris gagnés', (g) => pourcent(g.taux, 0, false), (g) => g.taux], mise: ['Mises', (g) => argent(g.mise, false, 0), (g) => g.mise] };
  let lignes = $state('Surface'), colonnes = $state('Compétition'), mesure = $state('gain');
  const T = $derived(croiser(paris, lignes, colonnes)), M = $derived(MES[mesure]), signe = $derived(['gain', 'roi', 'ecart'].includes(mesure));
  // Un ROI extreme sur trois paris ne doit pas eteindre les autres cases.
  const forces = $derived(T.lignes.flatMap((l) => l.cases).filter((g) => g && (mesure !== 'roi' || g.paris >= MATCHS_MIN)).map((g) => Math.abs(M[2](g)))), borne = $derived(Math.max(...forces, 1e-9)), total = $derived(synthese(paris));
  function fond(g) { const v = M[2](g); if (mesure === 'roi' && g.paris < MATCHS_MIN) return ''; const p = Math.round(8 + Math.min(1, Math.abs(v) / borne) * 52); return `background: color-mix(in srgb, ${signe ? (v < 0 ? 'var(--rouge)' : 'var(--vert)') : 'var(--bleu)'} ${p}%, var(--carte))`; }
  const autres = (k) => D.filter((x) => x !== k).map((x) => [x, NOM(x)]);
</script>

<header><Deroulant nom="Mesure" classe="pp fonce" fleche={13} valeur={mesure} options={Object.entries(MES).map(([k, m]) => [k, m[0]])} changer={(v) => (mesure = v)}>{M[0]}</Deroulant><span class="discret">par</span><Deroulant nom="Lignes" classe="pp fonce" fleche={13} valeur={lignes} options={autres(colonnes)} changer={(v) => (lignes = v)}>{NOM(lignes).toLowerCase()}</Deroulant><span class="discret">et</span><Deroulant nom="Colonnes" classe="pp fonce" fleche={13} valeur={colonnes} options={autres(lignes)} changer={(v) => (colonnes = v)}>{NOM(colonnes).toLowerCase()}</Deroulant></header>
{#if T.lignes.length}<div class="cadre tab"><table><thead><tr><th></th>{#each T.colonnes as c (c.nom)}<th>{c.nom}</th>{/each}<th>Total</th></tr></thead><tbody>
  {#each T.lignes as l (l.nom)}<tr><th>{l.nom}</th>{#each l.cases as g, i (T.colonnes[i].nom)}<td>{#if g}<button type="button" class={{ peu: mesure === 'roi' && g.paris < MATCHS_MIN }} style={fond(g)} title="{l.nom}, {T.colonnes[i].nom} : {nombre(g.paris)} paris, {argent(g.gain)}" onclick={() => garder([[lignes, l.nom], [colonnes, T.colonnes[i].nom]])}>{M[1](g)}<small>{nombre(g.paris)}</small></button>{:else}<span class="nul"></span>{/if}</td>{/each}<td class="tot">{M[1](l)}</td></tr>{/each}
  <tr class="pied"><th>Total</th>{#each T.colonnes as c (c.nom)}<td class="tot">{M[1](c)}</td>{/each}<td class="tot">{M[1](total)}</td></tr></tbody></table></div>
  <p class="note">En petit, le nombre de paris. Touche une case pour lire ces paris. {mesure === 'roi' ? `Sous ${MATCHS_MIN} paris, la case reste grise : un ROI n’y veut rien dire.` : 'Plus une case compte de paris, plus elle pèse.'}</p>
{:else}<p class="note">Aucun pari avec ces filtres.</p>{/if}

<style>
  :global(.fonce) { color: var(--encre) !important; } .cadre { overflow-x: auto; padding: 0 18px; } table { border-collapse: separate; border-spacing: 4px; width: 100%; margin: 0 -4px; } th { font-size: 13.500px; font-weight: 600; color: var(--e2); padding: 6px 4px; white-space: nowrap; } tbody th { text-align: left; color: var(--encre); font-size: 15px; padding-right: 14px; } td { min-width: 84px; padding: 0; text-align: center; }
  button, .nul { display: flex; flex-direction: column; align-items: center; justify-content: center; width: 100%; height: 50px; border-radius: 9px; font-weight: 700; background: var(--leve); transition: filter 0.2s; } button:hover { filter: brightness(1.25); } button small { font-size: 12px; color: rgb(255 255 255 / 0.72); font-weight: 500; } .nul { background: rgb(255 255 255 / 0.02); } .peu { color: var(--e2); font-weight: 600; } .tot { font-weight: 700; white-space: nowrap; color: var(--e2); } .pied th, .pied td { padding-top: 8px; } .note { color: var(--e2); font-size: 14px; padding: 12px 18px 16px; }
</style>
