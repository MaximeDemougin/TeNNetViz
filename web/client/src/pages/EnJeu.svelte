<script>
  // Les paris pas encore regles : quatre chiffres, la liste, et la fiche du pari choisi.
  import Carte from '../composants/Carte.svelte';
  import FicheCorps from '../composants/FicheCorps.svelte';
  import Note from '../composants/Note.svelte';
  import Segments from '../composants/Segments.svelte';
  import Table from '../composants/Table.svelte';
  import Tournoi from '../composants/Tournoi.svelte';
  import { survol } from '../lib/bulle.svelte.js';
  import { large } from '../lib/ecran.svelte.js';
  import { etat, precis, ramener } from '../lib/etat.svelte.js';
  import { cote, dans, date, heure, instant, jourDe, nombre, pluriel, pourcent, ton, uniques } from '../lib/format.js';
  import { enDirect } from '../lib/paris.js';
  const K = ['ATP', 'WTA', 'Doubles'], som = (l, k) => l.reduce((a, p) => a + (p[k] ?? 0), 0);
  let garde = $state.raw([]), ordre = $state('heure'), voulu = $state(null);
  const P = $derived(uniques(etat.suivi.en_cours, (p) => p.id + p.joueur).map((p) => ({ ...p, t: instant(p.quand), m: ramener(p.mise, p.mise), g: ramener(p.possible, p.mise), e: ramener(p.attendu, p.mise), direct: p.commence ? enDirect(etat.direct, p) : null })));
  const V = $derived(P.filter((p) => !garde.length || garde.includes(p.circuit))), commences = $derived(V.filter((p) => p.commence).length), suivant = $derived(V.find((p) => p.t > etat.maintenant)), engage = $derived(etat.suivi.bankroll ? (som(V, 'mise') / etat.suivi.bankroll) * 100 : null);
  const jour = (p) => { const j = jourDe(p.t), a = jourDe(etat.maintenant); return p.commence ? 'En ce moment' : Number.isNaN(j) ? 'Heure inconnue' : j === a ? 'Aujourd’hui' : j === a + 1 ? 'Demain' : date(j); };
  const tournoi = (p) => p.tournoi + p.circuit, premier = $derived(new Map([...V].reverse().map((p) => [tournoi(p), p.commence ? 0 : p.t || 9e15])));
  const L = $derived(ordre === 'heure' ? [...V].sort((a, b) => b.commence - a.commence || (a.t || 9e15) - (b.t || 9e15)) : [...V].sort((a, b) => premier.get(tournoi(a)) - premier.get(tournoi(b)) || tournoi(a).localeCompare(tournoi(b)) || a.t - b.t));
  const choisi = $derived(L.find((p) => p.cle === voulu) ?? L[0]), ouvrir = (p) => (large.current ? (voulu = p.cle) : (etat.fiche = p)), barres = (k) => V.map((p) => ({ v: p[k] ?? 0, nom: p.joueur, dit: precis(p[k], k !== 'm') }));
  const colonnes = [{ cle: 'h', nom: 'Heure', val: (p) => p.t, dessin: true, gauche: true }, { cle: 'match', nom: 'Match', val: (p) => p.joueur, dessin: true, gauche: true }, { cle: 'tournoi', nom: 'Tournoi', val: (p) => p.tournoi, ecrire: (p) => p.tournoi, gauche: true, plus: true }, { cle: 'm', nom: 'Mise', val: (p) => p.m, ecrire: (p) => precis(p.m, false), plus: true }, { cle: 'cote', nom: 'Cote', val: (p) => p.cote, ecrire: (p) => cote(p.cote), plus: true }, { cle: 'juste', nom: 'Prédiction', val: (p) => p.juste, ecrire: (p) => cote(p.juste), plus: true },
    { cle: 'marge', nom: 'Marge', val: (p) => p.marge, dessin: true, large: true }, { cle: 'g', nom: 'À gagner', val: (p) => p.g, dessin: true }];
</script>

{#snippet dessin(k, p)}
  {#if k === 'h'}{#if p.commence}<span class="live">{p.direct ? `${p.direct.set}${p.direct.set > 1 ? 'e' : 'er'} set` : 'en cours'}</span>{:else}<span class="discret">{heure(p.t)}</span>{/if}
  {:else if k === 'match'}<span class="duo"><span class="deuxl"><span class="moi"><b>{p.joueur}</b></span><span><b>{p.adverse}</b></span></span>{#if p.direct}<span class="sets2">{#each p.direct.joueurs as j, i (i)}<span>{#each j.jeux as n, z (z)}<b class={{ w: z === j.jeux.length - 1 || +n > +p.direct.joueurs[1 - i].jeux[z] }}>{n}</b>{/each}<b class="pt">{j.point}</b></span>{/each}</span>{/if}</span>
  {:else if k === 'marge'}<Note v={p.marge} vert={etat.suivi.marge_min} />
  {:else}<span class="pile"><b>{precis(p.g)}</b>{#if p.direct && p.direct.sortie !== null}<small>sortir <span class={ton(p.direct.sortie)}>{precis(ramener(p.direct.sortie, p.mise))}</span></small>{/if}</span>{/if}
{/snippet}
{#snippet entete(p)}{#if ordre === 'heure'}<p class="jour">{jour(p)}</p>{:else}<Tournoi nom={p.tournoi} circuit={p.circuit} surface={p.surface} />{/if}{/snippet}

<div class="tout">
  <div class="nav2"><h1>Paris en cours</h1><div class="rangee">{#each K.map((k) => [k, P.filter((p) => p.circuit === k)]) as [k, l] (k)}<button type="button" class="p circuit {k}" aria-pressed={garde.includes(k)} disabled={!l.length} onclick={() => (garde = garde.includes(k) ? garde.filter((x) => x !== k) : [...garde, k])} {@attach survol(() => ({ classe: k, titre: `${k}, ${pluriel(l.length, 'pari')}`, lignes: [['Mises', precis(som(l, 'm'), false)], ['À gagner', precis(som(l, 'g')), 'v'], ['Marges', precis(som(l, 'e'))]] }))}><i></i>{k}<small>{l.length}</small></button>{/each}</div></div>
  {#if !P.length}<div class="ct rien"><p>Aucun pari en attente.</p><a class="bt" href="#a-venir">Voir les matchs à venir</a></div>
  {:else}
  <div class="k4">
    <Carte teinte="vert" titre="À gagner" valeur={precis(som(V, 'g'))} barres={barres('g')}>si tout gagne</Carte>
    <Carte teinte="bleu" titre="Marges attendues" valeur={precis(som(V, 'e'))} barres={barres('e')}>{pourcent(som(V, 'm') ? (som(V, 'e') / som(V, 'm')) * 100 : 0)} des mises</Carte>
    <Carte teinte="ambre" titre="Mises" valeur={precis(som(V, 'm'), false)} barres={barres('m')}>{!etat.unites && engage !== null ? `${nombre(engage, 1)} % de la bankroll` : 'engagées'}</Carte>
    <Carte teinte="encre" titre="Paris" valeur={nombre(V.length)}>{commences ? pluriel(commences, 'commencé') : suivant ? `prochain ${dans(suivant.t - etat.maintenant)}` : 'aucun commencé'}</Carte>
  </div>
  <div class="avec"><div class="ct"><header><h2>La liste</h2><Segments nom="Ranger" options={[['heure', 'Par heure'], ['tournoi', 'Par tournoi']]} valeur={ordre} changer={(v) => (ordre = v)} /></header>
      <Table {colonnes} lignes={L} cle={(p) => p.cle} {dessin} {entete} nom="en-cours" groupe={ordre === 'heure' ? jour : tournoi} titre="Paris en cours" clic={ouvrir} choisi={(p) => large.current && p === choisi} teinter={(p) => p.circuit} bulle={(p) => ({ titre: p.joueur, sous: [p.circuit, p.tour, p.surface].filter(Boolean).join(', ') })} /></div>
    {#if large.current && choisi}<aside class="ct panneau" aria-label="Le pari choisi"><FicheCorps sujet={choisi} /></aside>{/if}</div>
  {/if}
</div>

<style>
  .rien { padding: 24px; display: grid; justify-items: start; gap: 14px; } .p small { color: inherit; opacity: 0.6; } .p:disabled { opacity: 0.4; } .jour { padding: 14px 12px 6px; text-align: left; color: var(--e2); } .live { color: #ff8785; } .duo { display: flex; align-items: center; justify-content: space-between; gap: 14px; } .pile { justify-items: end; gap: 0; } .deuxl { font-size: 17px; }
</style>
