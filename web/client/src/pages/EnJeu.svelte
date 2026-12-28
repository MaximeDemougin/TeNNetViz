<script>
  // Les paris pas encore regles : une carte chacun, rangees par circuit comme sur le site d'origine.
  import Billet from '../composants/Billet.svelte';
  import Faits from '../composants/Faits.svelte';
  import Segments from '../composants/Segments.svelte';
  import { etat, precis, ramener } from '../lib/etat.svelte.js';
  import { cote, dans, date, instant, jourDe, nombre, pluriel, pourcent, quand, ton, uniques } from '../lib/format.js';
  import { enDirect } from '../lib/paris.js';
  import { garder, lireGarde } from '../lib/garde.js';
  const K = ['ATP', 'WTA', 'Doubles'], som = (l, k) => l.reduce((a, p) => a + (p[k] ?? 0), 0);
  let garde = $state.raw([]), ordre = $state(lireGarde('en-cours') === 'heure' ? 'heure' : 'circuit');
  const P = $derived(uniques(etat.suivi.en_cours, (p) => p.id + p.joueur).map((p) => ({ ...p, t: instant(p.quand), m: ramener(p.mise, p.mise), g: ramener(p.possible, p.mise), e: ramener(p.attendu, p.mise), direct: p.commence ? enDirect(etat.direct, p) : null })).sort((a, b) => b.commence - a.commence || (a.t || 9e15) - (b.t || 9e15)));
  const V = $derived(P.filter((p) => !garde.length || garde.includes(p.circuit))), engage = $derived(etat.suivi.bankroll ? (som(V, 'mise') / etat.suivi.bankroll) * 100 : null);
  const jour = (p) => { const j = jourDe(p.t), a = jourDe(etat.maintenant); return p.commence ? 'En ce moment' : Number.isNaN(j) ? 'Heure inconnue' : j === a ? 'Aujourd’hui' : j === a + 1 ? 'Demain' : date(j); };
  const groupes = $derived.by(() => { const de = ordre === 'circuit' ? (p) => p.circuit : jour, M = new Map(ordre === 'circuit' ? K.map((k) => [k, []]) : []); for (const p of V) { const k = de(p); if (!M.has(k)) M.set(k, []); M.get(k).push(p); } return [...M].filter(([, l]) => l.length); });
  const lignes = (p) => [['Pari sur', p.joueur, 'v'], ['Mise', precis(p.m, false), 'a'], ['Cote', cote(p.cote)], ['Prédiction', cote(p.juste)], ['Marge', p.e === null || p.e === undefined ? pourcent(p.marge) : `${precis(p.e)} (${pourcent(p.marge)})`, p.marge < 0 ? 'r' : 'b']];
  const pied = (p) => [...(p.direct && p.direct.sortie !== null ? [['En sortant', precis(ramener(p.direct.sortie, p.mise)), ton(p.direct.sortie)]] : []), ['Gain potentiel', precis(p.g), 'v']];
</script>

<div class="tout">
  <div class="nav2"><h1>Paris en cours<small>{V.length || ''}</small></h1><div class="rangee">{#each K.map((k) => [k, P.filter((p) => p.circuit === k).length]) as [k, n] (k)}<button type="button" class="p {k}" aria-pressed={garde.includes(k)} disabled={!n} onclick={() => (garde = garde.includes(k) ? garde.filter((x) => x !== k) : [...garde, k])}><i></i>{k}</button>{/each}<Segments nom="Ranger" options={[['circuit', 'Par circuit'], ['heure', 'Par heure']]} valeur={ordre} changer={(v) => garder('en-cours', (ordre = v))} /></div></div>
  {#if !P.length}<div class="ct rien"><p>Aucun pari en attente.</p><a class="bt" href="#a-venir">Voir les matchs à venir</a></div>
  {:else}
    <Faits faits={[{ nom: 'Misé', v: precis(som(V, 'm'), false), dit: !etat.unites && engage !== null ? { titre: `${nombre(engage, 1)} % de la bankroll` } : null }, { nom: 'À gagner', v: precis(som(V, 'g')), ton: 'v', dit: { titre: 'Si tout gagne', lignes: [['Marge attendue', precis(som(V, 'e'))]] } }]} />
    {#each groupes as [k, l] (k)}<section class={K.includes(k) ? k : ''}><div class="groupe"><h2>{#if K.includes(k)}<i></i>{/if}{k}<small>{l.length}</small></h2></div>
      <div class="billets">{#each l as p (p.cle)}<Billet point={ordre !== 'circuit'} circuit={p.circuit} tournoi={p.tournoi} vif={p.commence} quand={p.commence ? (p.direct ? `${p.direct.set}${p.direct.set > 1 ? 'e' : 'er'} set` : 'en cours') : quand(p.t, etat.maintenant)} noms={[p.joueur, p.adverse]} nom="{p.joueur} contre {p.adverse}" sets={p.direct} lignes={lignes(p)} pied={pied(p)} ouvrir={() => (etat.fiche = p)} />{/each}</div></section>{/each}
  {/if}
</div>

<style> .rien { padding: 26px; display: grid; justify-items: start; gap: 14px; } .p:disabled { opacity: 0.4; } </style>
