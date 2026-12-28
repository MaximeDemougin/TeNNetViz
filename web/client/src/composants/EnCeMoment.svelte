<script>
  // La reponse a « ou j'en suis, la, maintenant ? », avant tout reglage.
  import Icone from './Icone.svelte';
  import { creux } from '../lib/calculs.js';
  import { argent, etat } from '../lib/etat.svelte.js';
  import { dans, instant, nombre, pluriel, quand, ton } from '../lib/format.js';
  const P = $derived([['Aujourd’hui', 1], ['7 jours', 7], ['30 jours', 30]].map(([nom, n]) => ({ nom, ...etat.derniers(n) })));
  const suivant = $derived(etat.suivi.en_cours.find((p) => instant(p.quand) > etat.maintenant)), baisse = $derived(creux(etat.paris)?.actuel ?? 0);
</script>

<div class="fil">
  {#each P as p (p.nom)}<div><span>{p.nom}</span><b class={ton(p.gain)}>{p.paris ? argent(p.gain) : '—'}</b><small>{p.paris ? pluriel(p.paris, 'pari') : 'aucun pari réglé'}</small></div>{/each}
  <div><span>Depuis le sommet</span><b class={baisse < 0 ? 'r' : ''}>{baisse < 0 ? argent(baisse) : 'au plus haut'}</b><small>{#if etat.unites}{:else if baisse < 0 && etat.suivi.bankroll}{nombre((-baisse / etat.suivi.bankroll) * 100, 1)} % de la bankroll{:else if etat.suivi.bankroll}bankroll {argent(etat.suivi.bankroll, false, 0)}{/if}</small></div>
  {#if suivant}<button type="button" onclick={() => (etat.fiche = suivant)}><span>Prochain match</span><b>{quand(instant(suivant.quand), etat.maintenant)}</b><small>{suivant.joueur}, {dans(instant(suivant.quand) - etat.maintenant)}</small></button>{/if}
  {#if etat.alertes.length}<a href="#sante"><span>À vérifier</span><b class="a"><Icone nom="alerte" taille={18} />{etat.alertes.length}</b><small>{etat.alertes[0].titre}</small></a>{/if}
</div>

<style>
  .fil { display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); border: 1px solid var(--trait); border-radius: 12px; overflow: hidden; background: rgb(255 255 255 / 0.02); }
  .fil > * { padding: 11px 16px 12px; border-left: 1px solid var(--trait); display: grid; align-content: start; text-decoration: none; } .fil > :first-child { border: 0; } span { color: var(--e2); font-size: 15px; white-space: nowrap; } b { font-size: 20px; font-weight: 700; white-space: nowrap; display: flex; align-items: center; gap: 6px; } small { font-size: 14.500px; line-height: 1.25; }
  button:hover, a:hover { background: var(--leve); }
  @media (max-width: 1100px) { .fil { grid-auto-flow: row; grid-template-columns: repeat(3, minmax(0, 1fr)); } .fil > * { border-left: 0; box-shadow: 0 0 0 0.5px var(--trait); } }
  @media (max-width: 560px) { .fil > * { padding: 9px 11px; } .fil > :nth-child(n + 4) { grid-column: 1 / -1; grid-template-columns: 1fr auto; } .fil > :nth-child(n + 4) small { grid-column: 1 / -1; } b { font-size: 18px; } }
</style>
