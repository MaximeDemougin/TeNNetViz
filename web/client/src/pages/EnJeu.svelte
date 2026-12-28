<script>
  // Les paris pas encore regles : quatre chiffres, trois circuits, la liste, et
  // la fiche du pari choisi a cote.
  import Carte from '../composants/Carte.svelte';
  import FicheCorps from '../composants/FicheCorps.svelte';
  import Note from '../composants/Note.svelte';
  import Segments from '../composants/Segments.svelte';
  import Table from '../composants/Table.svelte';
  import Tournoi from '../composants/Tournoi.svelte';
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
  const choisi = $derived(L.find((p) => p.cle === voulu) ?? L[0]), ouvrir = (p) => (large.current ? (voulu = p.cle) : (etat.fiche = p));
  const barres = (k) => V.map((p) => ({ v: p[k] ?? 0, titre: `${p.joueur} : ${precis(p[k])}` }));
  const colonnes = [{ cle: 'h', nom: 'Heure', val: (p) => p.t, dessin: true, gauche: true }, { cle: 'match', nom: 'Match', val: (p) => p.joueur, dessin: true, gauche: true }, { cle: 'ou', nom: 'Tournoi', val: (p) => p.tournoi, dessin: true, gauche: true, classe: 'large' }, { cle: 'cote', nom: 'Cote', val: (p) => p.cote, ecrire: (p) => cote(p.cote), classe: 'large' }, { cle: 'juste', nom: 'Prédiction', val: (p) => p.juste, ecrire: (p) => cote(p.juste), classe: 'serre' },
    { cle: 'marge', nom: 'Marge', val: (p) => p.marge, dessin: true, classe: 'large' }, { cle: 'm', nom: 'Mise', val: (p) => p.m, ecrire: (p) => precis(p.m, false), ton: () => 'a', classe: 'large' }, { cle: 'g', nom: 'Gain potentiel', val: (p) => p.g, dessin: true }];
</script>

{#snippet dessin(k, p)}
  {#if k === 'h'}<span class="hr">{heure(p.t)}{#if p.commence}<b>{p.direct ? `${p.direct.set}${p.direct.set > 1 ? 'e' : 'er'} set` : 'en cours'}</b>{/if}</span>
  {:else if k === 'match'}<span class="duo"><span class="deuxl"><span class="moi"><b>{p.joueur}</b></span><span><b>{p.adverse}</b></span></span>{#if p.direct}<span class="sets2">{#each p.direct.joueurs as j, i (i)}<span>{#each j.jeux as n, z (z)}<b class={{ w: z === j.jeux.length - 1 || +n > +p.direct.joueurs[1 - i].jeux[z] }}>{n}</b>{/each}<b class="pt">{j.point}</b></span>{/each}</span>{/if}</span>
  {:else if k === 'ou'}<span class="deuxl"><span class="plein"><b>{p.tournoi}</b></span><span><b class="c ci">{p.circuit}</b><b>{[p.tour, p.surface].filter(Boolean).join(', ')}</b></span></span>
  {:else if k === 'marge'}<Note v={p.marge} vert={etat.suivi.marge_min} />
  {:else}<span class="pile"><b class="v">{precis(p.g)}</b>{#if p.direct?.sortie !== null && p.direct}<small>sortie <b class={ton(p.direct.sortie)}>{precis(ramener(p.direct.sortie, p.mise))}</b></small>{/if}</span>{/if}
{/snippet}
{#snippet entete(p)}{#if ordre === 'heure'}<p class="jour"><b>{jour(p)}</b><span>{pluriel(L.filter((x) => jour(x) === jour(p)).length, 'pari')}</span></p>{:else}<Tournoi nom={p.tournoi} circuit={p.circuit} surface={p.surface} />{/if}{/snippet}

<div class="tout">
  <div class="nav2"><h1>Paris en cours</h1>{#if suivant}<p class="discret">Prochain : <b class="blanc">{suivant.joueur}</b>, {dans(suivant.t - etat.maintenant)}</p>{/if}</div>
  {#if !P.length}<div class="ct rien"><p>Aucun pari en attente.</p><a class="bt" href="#a-venir">Voir les matchs à venir</a></div>
  {:else}
  <div class="k4">
    <Carte teinte="vert" icone="liste" titre="Total paris" valeur={nombre(V.length)}>{commences ? `dont ${pluriel(commences, 'commencé')}` : 'aucun commencé'}</Carte>
    <Carte teinte="ambre" icone="euro" titre="Mises totales" valeur={precis(som(V, 'm'), false)} barres={barres('m')}>{!etat.unites && engage !== null ? `${nombre(engage, 1)} % de la bankroll` : 'engagées'}</Carte>
    <Carte teinte="vert" icone="gain" titre="Gains potentiels" valeur={precis(som(V, 'g'))} barres={barres('g')}>si tout gagne</Carte>
    <Carte teinte="bleu" icone="attendu" titre="Marges attendues" valeur={precis(som(V, 'e'))} barres={barres('e')}>{pourcent(som(V, 'm') ? (som(V, 'e') / som(V, 'm')) * 100 : 0)} des mises</Carte>
  </div>
  <div class="k3">{#each K.map((k) => [k, P.filter((p) => p.circuit === k)]) as [k, l] (k)}<button type="button" class={['circuit', k, { off: garde.length && !garde.includes(k) }]} aria-pressed={garde.includes(k)} disabled={!l.length} onclick={() => (garde = garde.includes(k) ? garde.filter((x) => x !== k) : [...garde, k])}>
    <b class="t">{k}</b><span><small>Paris</small><b>{l.length}</b></span><span><small>Mises</small><b class="a">{precis(som(l, 'm'), false)}</b></span><span><small>Gains pot.</small><b class="v">{precis(som(l, 'g'))}</b></span><span><small>Marges</small><b class="bleu">{precis(som(l, 'e'))}</b></span></button>{/each}</div>
  <div class="avec"><div class="ct"><header><h2>{garde.length ? garde.join(' et ') : 'Tous les paris'}</h2><Segments nom="Ranger" options={[['heure', 'Par heure'], ['tournoi', 'Par tournoi']]} valeur={ordre} changer={(v) => (ordre = v)} /></header>
      <Table {colonnes} lignes={L} cle={(p) => p.cle} {dessin} {entete} groupe={ordre === 'heure' ? jour : tournoi} titre="Paris en cours" clic={ouvrir} choisi={(p) => large.current && p === choisi} teinter={(p) => p.circuit} /></div>
    {#if large.current && choisi}<aside class="ct panneau" aria-label="Le pari choisi"><FicheCorps sujet={choisi} /></aside>{/if}</div>
  {/if}
</div>

<style>
  .blanc { color: var(--encre); } .rien { padding: 22px; display: grid; justify-items: start; gap: 14px; } .circuit { background: var(--carte); border-radius: 16px; padding: 13px 16px; display: grid; grid-template-columns: repeat(4, auto); justify-content: space-between; gap: 8px 10px; box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--c) 26%, transparent); transition: opacity 0.25s, box-shadow 0.25s; } .circuit:hover:not(:disabled) { box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--c) 60%, transparent); } .circuit[aria-pressed='true'] { box-shadow: inset 0 0 0 1.5px var(--c); } .off, .circuit:disabled { opacity: 0.45; }
  .t { grid-column: 1 / -1; color: var(--c); font-size: 17px; } .circuit small { display: block; font-size: 13px; } .circuit span > b { font-size: 16px; white-space: nowrap; } .bleu { color: var(--bleu); } .jour { display: flex; justify-content: space-between; padding: 10px 18px; text-align: left; } .jour span { color: var(--e2); font-weight: 500; }
  .hr { display: grid; color: var(--e2); font-weight: 500; } .hr b { color: #ff7b78; font-size: 13px; } .duo { display: flex; align-items: center; justify-content: space-between; gap: 14px; } .plein { color: var(--encre) !important; } .plein + span { font-size: 13.500px; } .ci { flex: none; } .pile { justify-items: end; } .pile small { font-weight: 500; } :global(.avec td:has(.deuxl)) { height: 54px; }
  @media (max-width: 900px) { .circuit { grid-template-columns: 74px repeat(3, 1fr); align-items: center; } .t { grid-column: auto; } .circuit span:nth-of-type(1) { display: none; } .jour { padding-inline: 14px; } }
</style>
