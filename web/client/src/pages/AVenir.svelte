<script>
  // Les matchs a venir : pour chaque joueur, la prediction, la cote et la marge.
  import Carte from '../composants/Carte.svelte';
  import Deroulant from '../composants/Deroulant.svelte';
  import FicheCorps from '../composants/FicheCorps.svelte';
  import Note from '../composants/Note.svelte';
  import Segments from '../composants/Segments.svelte';
  import Table from '../composants/Table.svelte';
  import Tournoi from '../composants/Tournoi.svelte';
  import { sansAccents } from '../lib/calculs.js';
  import { large } from '../lib/ecran.svelte.js';
  import { etat } from '../lib/etat.svelte.js';
  import { cote, heure, instant, nombre, pluriel, pourcent, quand, uniques } from '../lib/format.js';
  let garde = $state.raw([]), vue = $state('ok'), ordre = $state('tournoi'), mini = $state(-99), q = $state(''), voulu = $state(null);
  const M = $derived(uniques(etat.suivi.a_venir ?? [], (m) => m.id).map((m) => ({ ...m, t: instant(m.quand), marge: Math.max(m.a.marge ?? -99, m.b.marge ?? -99), ok: m.a.ok || m.b.ok, texte: sansAccents(`${m.a.nom} ${m.b.nom} ${m.tournoi}`) })));
  const base = $derived(M.filter((m) => (!garde.length || garde.includes(m.circuit)) && m.texte.includes(sansAccents(q.trim())) && m.marge >= mini)), O = $derived(base.filter((m) => m.ok)), libres = $derived(O.filter((m) => !m.parie)), V = $derived({ prendre: libres, ok: O, tous: base }[vue]);
  const tournoi = (m) => m.tournoi + m.circuit, rang = $derived(new Map([...V].reverse().map((m) => [tournoi(m), m.t || 9e15])));
  const L = $derived(ordre === 'marge' ? [...V].sort((a, b) => b.marge - a.marge) : ordre === 'heure' ? V : [...V].sort((a, b) => rang.get(tournoi(a)) - rang.get(tournoi(b)) || tournoi(a).localeCompare(tournoi(b)) || a.t - b.t));
  const choisi = $derived(L.find((m) => m.cle === voulu) ?? L[0]), ouvrir = (m) => (large.current ? (voulu = m.cle) : (etat.fiche = m)), haut = $derived(O.reduce((a, m) => (!a || m.marge > a.marge ? m : a), null));
  const colonnes = $derived([{ cle: 'h', nom: 'Heure', val: (m) => m.t, ecrire: (m) => quand(m.t, etat.maintenant), gauche: true, ton: () => 'discret' }, { cle: 'match', nom: 'Match', val: (m) => m.a.nom, dessin: true, gauche: true }, ...(ordre === 'tournoi' ? [] : [{ cle: 'ou', nom: 'Tournoi', val: (m) => m.tournoi, dessin: true, gauche: true, classe: 'large' }]), { cle: 'tour', nom: 'Tour', val: (m) => m.tour, ecrire: (m) => m.tour, gauche: true, classe: 'moyen', ton: () => 'discret' },
    { cle: 'juste', nom: 'Prédiction', dessin: true, classe: 'large' }, { cle: 'prix', nom: 'Cote', dessin: true, classe: 'large' }, { cle: 'marge', nom: 'Marge', val: (m) => m.marge, dessin: true }]);
</script>

{#snippet dessin(k, m)}
  {#if k === 'match'}<span class="duo"><span class="deuxl">{#each [m.a, m.b] as p, i (i)}<span class={{ gagne: p.ok }}><b>{p.nom}</b></span>{/each}</span>{#if m.parie}<em>parié</em>{/if}</span>
  {:else if k === 'ou'}<span class="deuxl"><span class="gagne pl"><b>{m.tournoi}</b></span><span class="c"><b>{m.circuit}</b></span></span>
  {:else}<span class="pile">{#each [m.a, m.b] as p, i (i)}{#if k === 'marge'}<Note v={p.marge} vert={etat.suivi.marge_min} />{:else}<b class={{ discret: !p.ok }}>{cote(p[k])}</b>{/if}{/each}</span>{/if}
{/snippet}
{#snippet entete(m)}<Tournoi nom={m.tournoi} circuit={m.circuit} surface={m.surface} suite={m.niveau}><span class="discret nb">{pluriel(L.filter((x) => tournoi(x) === tournoi(m)).length, 'match')}</span></Tournoi>{/snippet}

<div class="tout">
  <div class="nav2"><h1>Matchs à venir</h1><div class="rangee">{#each ['ATP', 'WTA', 'Doubles'] as k (k)}<button type="button" class="p {k}" aria-pressed={garde.includes(k)} onclick={() => (garde = garde.includes(k) ? garde.filter((x) => x !== k) : [...garde, k])}><i></i>{k}<small>{M.filter((m) => m.circuit === k).length}</small></button>{/each}
    <Deroulant nom="Marge minimum" classe={mini > -99 ? 'p on' : 'p'} fleche={14} valeur={mini} options={[[-99, 'Toutes les marges'], [0, 'Marge positive'], [2, '2 % et plus'], [5, '5 % et plus'], [10, '10 % et plus']]} changer={(v) => (mini = v)}>{mini > -99 ? (mini ? `Marge ${mini} % et plus` : 'Marge positive') : 'Marge'}</Deroulant></div></div>
  {#if etat.suivi.a_venir === null}<div class="ct rien"><p>Les matchs à venir sont illisibles pour l’instant. Le reste du site n’est pas touché.</p></div>
  {:else}
  <div class="k4">
    <Carte teinte="bleu" icone="calendrier" titre="Matchs" valeur={nombre(base.length)}>cotes lues à {heure(instant(etat.suivi.cotes_maj))}</Carte>
    <Carte teinte="vert" icone="attendu" titre="Avec opportunité" valeur={nombre(O.length)}>plus de {nombre(etat.suivi.marge_min)} % de marge</Carte>
    <Carte teinte="ambre" icone="euro" titre="Pas encore pariées" valeur={nombre(libres.length)}>{O.length - libres.length} déjà prises</Carte>
    <Carte teinte="violet" icone="gain" titre="Marge moyenne" valeur={O.length ? pourcent(O.reduce((a, m) => a + m.marge, 0) / O.length) : '—'}>{haut ? `au mieux ${pourcent(haut.marge)}` : 'aucune opportunité'}</Carte>
  </div>
  <div class="avec"><div class="ct"><header><Segments nom="Matchs" options={[['ok', 'Opportunités', O.length], ['prendre', 'À prendre', libres.length], ['tous', 'Tous', base.length]]} valeur={vue} changer={(v) => (vue = v)} /><span class="pousse"></span><input class="champ" type="search" placeholder="Joueur ou tournoi" aria-label="Chercher un joueur ou un tournoi" bind:value={q} /><Deroulant nom="Ranger" classe="pp" fleche={13} valeur={ordre} options={[['tournoi', 'Par tournoi'], ['heure', 'Par heure'], ['marge', 'Par marge']]} changer={(v) => (ordre = v)}>{{ tournoi: 'Par tournoi', heure: 'Par heure', marge: 'Par marge' }[ordre]}</Deroulant></header>
      <Table {colonnes} lignes={L} cle={(m) => m.cle} {dessin} entete={entete} groupe={ordre === 'tournoi' ? tournoi : null} titre="Matchs à venir" clic={ouvrir} choisi={(m) => large.current && m === choisi} teinter={(m) => m.circuit} vide={vue === 'prendre' ? 'Tout ce qui valait le coup est déjà parié.' : 'Aucun match avec ces filtres.'} /></div>
    {#if large.current && choisi}<aside class="ct panneau" aria-label="Le match choisi"><FicheCorps sujet={choisi} /></aside>{/if}</div>
  {/if}
</div>

<style>
  .rien { padding: 22px; } .p small { font-size: 13px; opacity: 0.75; } .pousse { margin-left: auto; } .duo { display: flex; align-items: center; justify-content: space-between; gap: 12px; } em { font-style: normal; font-size: 13px; font-weight: 700; border-radius: 6px; padding: 1px 7px; background: rgb(251 191 36 / 0.16); color: var(--ambre); } .pile { justify-items: end; } .nb { font-weight: 500; font-size: 14px; } .pl { font-weight: 600 !important; } :global(td:has(.pile)) { height: 66px !important; } .pile { gap: 5px; }
  @media (max-width: 900px) { .pousse { display: none; } .champ { flex: 1; width: auto !important; } }
</style>
