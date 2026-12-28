<script>
  // Les matchs a venir : a chaque ligne, le joueur que le modele prefere au prix
  // du marche. Survoler donne l'autre camp.
  import Carte from '../composants/Carte.svelte';
  import Deroulant from '../composants/Deroulant.svelte';
  import FicheCorps from '../composants/FicheCorps.svelte';
  import Icone from '../composants/Icone.svelte';
  import Note from '../composants/Note.svelte';
  import Segments from '../composants/Segments.svelte';
  import Table from '../composants/Table.svelte';
  import Tournoi from '../composants/Tournoi.svelte';
  import { sansAccents } from '../lib/calculs.js';
  import { large } from '../lib/ecran.svelte.js';
  import { etat } from '../lib/etat.svelte.js';
  import { cote, heure, instant, nombre, pourcent, quand, uniques } from '../lib/format.js';
  let garde = $state.raw([]), vue = $state('ok'), ordre = $state('tournoi'), mini = $state(-99), q = $state(''), voulu = $state(null);
  const M = $derived(uniques(etat.suivi.a_venir ?? [], (m) => m.id).map((m) => { const [x, y] = (m.a.marge ?? -99) >= (m.b.marge ?? -99) ? [m.a, m.b] : [m.b, m.a]; return { ...m, x, y, t: instant(m.quand), marge: x.marge ?? -99, ok: m.a.ok || m.b.ok, texte: sansAccents(`${m.a.nom} ${m.b.nom} ${m.tournoi}`) }; }));
  const base = $derived(M.filter((m) => (!garde.length || garde.includes(m.circuit)) && m.texte.includes(sansAccents(q.trim())) && m.marge >= mini)), O = $derived(base.filter((m) => m.ok)), libres = $derived(O.filter((m) => !m.parie)), V = $derived({ prendre: libres, ok: O, tous: base }[vue]);
  const tournoi = (m) => m.tournoi + m.circuit, rang = $derived(new Map([...V].reverse().map((m) => [tournoi(m), m.t || 9e15])));
  const L = $derived(ordre === 'marge' ? [...V].sort((a, b) => b.marge - a.marge) : ordre === 'heure' ? V : [...V].sort((a, b) => rang.get(tournoi(a)) - rang.get(tournoi(b)) || tournoi(a).localeCompare(tournoi(b)) || a.t - b.t));
  const choisi = $derived(L.find((m) => m.cle === voulu) ?? L[0]), ouvrir = (m) => (large.current ? (voulu = m.cle) : (etat.fiche = m)), haut = $derived(O.reduce((a, m) => (!a || m.marge > a.marge ? m : a), null)), barres = $derived([...O].sort((a, b) => a.t - b.t).map((m) => ({ v: m.marge, nom: m.x.nom, dit: pourcent(m.marge) })));
  const colonnes = [{ cle: 'h', nom: 'Heure', val: (m) => m.t, ecrire: (m) => quand(m.t, etat.maintenant), gauche: true, ton: () => 'discret' }, { cle: 'match', nom: 'Match', val: (m) => m.x.nom, dessin: true, gauche: true }, { cle: 'tour', nom: 'Tour', val: (m) => m.tour, ecrire: (m) => m.tour, plus: true }, { cle: 'juste', nom: 'Prédiction', val: (m) => m.x.juste, ecrire: (m) => cote(m.x.juste), plus: true }, { cle: 'autre', nom: 'Marge en face', val: (m) => m.y.marge, ecrire: (m) => pourcent(m.y.marge), plus: true }, { cle: 'prix', nom: 'Cote', val: (m) => m.x.prix, ecrire: (m) => cote(m.x.prix), large: true }, { cle: 'marge', nom: 'Marge', val: (m) => m.marge, dessin: true }];
</script>

{#snippet dessin(k, m)}{#if k === 'match'}<span class="duo"><span class="deuxl"><span class={{ gagne: m.x.ok }}><b>{m.x.nom}</b></span><span><b>{m.y.nom}</b></span></span>{#if m.parie}<em aria-label="déjà parié"><Icone nom="ok" taille={14} trait={2.2} /></em>{/if}</span>{:else}<Note v={m.x.marge} vert={etat.suivi.marge_min} />{/if}{/snippet}
{#snippet entete(m)}<Tournoi nom={m.tournoi} circuit={m.circuit} surface={m.surface} />{/snippet}

<div class="tout">
  <div class="nav2"><h1>Matchs à venir</h1><div class="rangee">{#each ['ATP', 'WTA', 'Doubles'] as k (k)}<button type="button" class="p {k}" aria-pressed={garde.includes(k)} onclick={() => (garde = garde.includes(k) ? garde.filter((x) => x !== k) : [...garde, k])}><i></i>{k}</button>{/each}
    <Deroulant nom="Marge minimum" classe={mini > -99 ? 'p on' : 'p'} fleche={14} valeur={mini} options={[[-99, 'Toutes les marges'], [0, 'Marge positive'], [2, '2 % et plus'], [5, '5 % et plus'], [10, '10 % et plus']]} changer={(v) => (mini = v)}>{mini > -99 ? (mini ? `${mini} % et plus` : 'Positive') : 'Marge'}</Deroulant></div></div>
  {#if etat.suivi.a_venir === null}<div class="ct rien"><p>Les matchs à venir sont illisibles pour l’instant. Le reste du site n’est pas touché.</p></div>
  {:else}
  <div class="k4">
    <Carte teinte="vert" titre="Opportunités" valeur={nombre(O.length)} {barres}>sur {nombre(base.length)} matchs</Carte>
    <Carte teinte="ambre" titre="Encore à prendre" valeur={nombre(libres.length)}>{O.length - libres.length} déjà prises</Carte>
    <Carte teinte="violet" titre="Meilleure marge" valeur={haut ? pourcent(haut.marge) : '—'}>{haut ? haut.x.nom : 'aucune opportunité'}</Carte>
    <Carte teinte="encre" titre="Cotes lues à" valeur={heure(instant(etat.suivi.cotes_maj))}>commission déduite</Carte>
  </div>
  <div class="avec"><div class="ct"><header><Segments nom="Matchs" options={[['ok', 'Opportunités'], ['prendre', 'À prendre'], ['tous', 'Tous']]} valeur={vue} changer={(v) => (vue = v)} /><span class="pousse"></span><input class="champ" type="search" placeholder="Chercher" aria-label="Chercher un joueur ou un tournoi" bind:value={q} /><Deroulant nom="Ranger" classe="pp" fleche={13} valeur={ordre} options={[['tournoi', 'Par tournoi'], ['heure', 'Par heure'], ['marge', 'Par marge']]} changer={(v) => (ordre = v)}>{{ tournoi: 'Par tournoi', heure: 'Par heure', marge: 'Par marge' }[ordre]}</Deroulant></header>
      <Table {colonnes} lignes={L} cle={(m) => m.cle} {dessin} {entete} nom="a-venir" groupe={ordre === 'tournoi' ? tournoi : null} titre="Matchs à venir" clic={ouvrir} choisi={(m) => large.current && m === choisi} teinter={(m) => m.circuit} bulle={(m) => ({ titre: m.x.nom, sous: `contre ${m.y.nom}${m.parie ? ', déjà parié' : ''}` })} vide={vue === 'prendre' ? 'Tout ce qui valait le coup est déjà parié.' : 'Aucun match avec ces filtres.'} /></div>
    {#if large.current && choisi}<aside class="ct panneau" aria-label="Le match choisi"><FicheCorps sujet={choisi} /></aside>{/if}</div>
  {/if}
</div>

<style>
  .rien { padding: 24px; } .pousse { margin-left: auto; } .champ { width: 150px !important; transition: width 0.35s var(--souple), background 0.2s; } .champ:focus { width: 210px !important; } .duo { display: flex; align-items: center; gap: 14px; } em { display: grid; place-items: center; width: 24px; height: 24px; border-radius: 50%; background: rgb(251 191 36 / 0.16); color: var(--ambre); flex: none; } .deuxl { font-size: 17px; }
  @media (max-width: 900px) { .pousse { display: none; } .champ { flex: 1 1 160px; min-width: 160px; width: auto !important; } }
</style>
