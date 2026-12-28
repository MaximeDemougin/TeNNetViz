<script>
  // Le tableau croise : deux decoupages a la fois. Toucher une case garde ces
  // paris-la, pour les lire un par un.
  import Deroulant from './Deroulant.svelte';
  import { survol } from '../lib/bulle.svelte.js';
  import { MATCHS_MIN, croiser, regrouper, synthese } from '../lib/calculs.js';
  import { argent, etat } from '../lib/etat.svelte.js';
  import { nombre, pourcent, ton } from '../lib/format.js';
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
  {#each T.lignes as l (l.nom)}<tr><th>{l.nom}</th>{#each l.cases as g, i (T.colonnes[i].nom)}<td>{#if g}<button type="button" class={{ peu: mesure === 'roi' && g.paris < MATCHS_MIN }} style={fond(g)} data-case="{l.nom}|{T.colonnes[i].nom}" onclick={() => garder([[lignes, l.nom], [colonnes, T.colonnes[i].nom]])} {@attach survol(() => ({ titre: l.nom, sous: T.colonnes[i].nom, lignes: [['Gains', argent(g.gain), ton(g.gain)], ['ROI', pourcent(g.roi), ton(g.roi)], ['Attendu', argent(g.attendu)], ['Paris', nombre(g.paris)]] }), null, null, 'dessus')}>{M[1](g)}</button>{:else}<span class="nul"></span>{/if}</td>{/each}<td class="tot">{M[1](l)}</td></tr>{/each}
  <tr class="pied"><th>Total</th>{#each T.colonnes as c (c.nom)}<td class="tot">{M[1](c)}</td>{/each}<td class="tot">{M[1](total)}</td></tr></tbody></table></div>
  <p class="note">Touche une case pour lire ses paris.{mesure === 'roi' ? ` En gris : moins de ${MATCHS_MIN} paris.` : ''}</p>
{:else}<p class="note">Aucun pari avec ces filtres.</p>{/if}

<style>
  :global(.fonce) { color: var(--encre) !important; background: var(--leve); } .cadre { overflow-x: auto; padding: 4px var(--bord) 0; } table { border-collapse: separate; border-spacing: 6px; width: calc(100% + 12px); margin: 0 -6px; } th { font-weight: 400; color: var(--e2); padding: 6px 4px; white-space: nowrap; } tbody th { text-align: left; color: var(--encre); padding-right: 14px; } td { min-width: 92px; padding: 0; text-align: center; }
  button, .nul { display: grid; place-items: center; width: 100%; height: 58px; border-radius: 14px; font-weight: 600; font-size: 17px; background: var(--leve); transition: scale 0.3s var(--souple), opacity 0.25s; } @media (hover: hover) { button:hover { scale: 1.06; } table:has(td button:hover) td button:not(:hover) { opacity: 0.45; } } .nul { background: rgb(255 255 255 / 0.02); } .peu { color: var(--e2); font-weight: 400; } .tot { white-space: nowrap; color: var(--e2); } .pied th, .pied td { padding-top: 8px; } .note { color: var(--e2); padding: 12px var(--bord) 24px; }
</style>
