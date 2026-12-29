<script>
  // Les matchs a venir, en cartes eux aussi : le joueur que le modele prefere au
  // prix du marche, et la marge dans le cadre. L'autre camp est dans la fiche.
  import Emo from '../composants/Emo.svelte';
  import Billet from '../composants/Billet.svelte';
  import Deroulant from '../composants/Deroulant.svelte';
  import Filtrer from '../composants/Filtrer.svelte';
  import Poses from '../composants/Poses.svelte';
  import Segments from '../composants/Segments.svelte';
  import Suite from '../composants/Suite.svelte';
  import { groupes as situer, sansAccents } from '../lib/calculs.js';
  import { etat } from '../lib/etat.svelte.js';
  import { Filtre, filtrer } from '../lib/filtre.svelte.js';
  import { cote, heure, instant, pourcent, quand, uniques } from '../lib/format.js';
  const K = ['ATP', 'WTA', 'Doubles'];
  const choix = new Filtre();
  let vue = $state('ok'), ordre = $state('tournoi'), q = $state(''), n = $state(30);
  const M = $derived(uniques(etat.suivi.a_venir ?? [], (m) => m.id).map((m) => { const [x, y] = (m.a.marge ?? -99) >= (m.b.marge ?? -99) ? [m.a, m.b] : [m.b, m.a]; return { ...m, x, y, g: situer({ ...m, joueur: x.nom, cote: x.prix, marge: x.marge }), cote: x.prix, t: instant(m.quand), marge: x.marge ?? -99, ok: m.a.ok || m.b.ok, texte: sansAccents(`${m.a.nom} ${m.b.nom} ${m.tournoi}`) }; }));
  const base = $derived(filtrer(M, choix.f).filter((m) => m.texte.includes(sansAccents(q.trim())))), O = $derived(base.filter((m) => m.ok)), libres = $derived(O.filter((m) => !m.parie)), V = $derived({ prendre: libres, ok: O, tous: base }[vue]);
  const tournoi = (m) => m.tournoi + m.circuit, rang = $derived(new Map([...V].reverse().map((m) => [tournoi(m), m.t || 9e15])));
  const L = $derived(ordre === 'marge' ? [...V].sort((a, b) => b.marge - a.marge) : ordre === 'heure' ? V : [...V].sort((a, b) => rang.get(tournoi(a)) - rang.get(tournoi(b)) || tournoi(a).localeCompare(tournoi(b)) || a.t - b.t));
  // On repart du debut quand ON change la liste ; pas quand la minute l'actualise.
  $effect.pre(() => { vue; ordre; q; choix.f; n = 30; });
  const groupes = $derived.by(() => { const G = new Map(); for (const m of L.slice(0, n)) { const k = ordre === 'tournoi' ? tournoi(m) : ''; if (!G.has(k)) G.set(k, []); G.get(k).push(m); } return [...G]; });
</script>

<div class="tout">
  <div class="nav2"><h1>Matchs à venir</h1><div class="rangee">{#each K as k (k)}<button type="button" class="p {k}" aria-pressed={choix.estFiltre('Compétition', k)} onclick={() => choix.basculer('Compétition', k)}><Emo de={k} />{k}</button>{/each}
    <Deroulant nom="Ranger" classe="p" fleche={14} valeur={ordre} options={[['tournoi', 'Par tournoi'], ['heure', 'Par heure'], ['marge', 'Par marge']]} changer={(v) => (ordre = v)}>{{ tournoi: 'Par tournoi', heure: 'Par heure', marge: 'Par marge' }[ordre]}</Deroulant><Filtrer sur={choix} liste={M} quoi="match" /></div></div>
  <Poses sur={choix} />
  {#if etat.suivi.a_venir === null}<div class="ct rien"><p>Les matchs à venir sont illisibles pour l’instant. Le reste du site n’est pas touché.</p></div>
  {:else}
    <div class="rangee outils"><Segments nom="Matchs" options={[['ok', 'Opportunités', O.length], ['prendre', 'À prendre', libres.length], ['tous', 'Tous', base.length]]} valeur={vue} changer={(v) => (vue = v)} /><span class="discret maj">cotes de {heure(instant(etat.suivi.cotes_maj))}</span><input class="champ" type="search" placeholder="Joueur ou tournoi" aria-label="Chercher un joueur ou un tournoi" bind:value={q} /></div>
    {#each groupes as [k, l] (k)}<section class={k && l[0].circuit}>{#if k}<div class="groupe"><h2><Emo de={l[0].circuit} />{l[0].tournoi}<small>{[l[0].circuit, l[0].surface?.toLowerCase()].filter(Boolean).join(', ')}</small></h2></div>{/if}
      <div class="billets">{#each l as m (m.cle)}<Billet fort={m.x.ok && m.x.marge >= 10} point={!k} circuit={m.circuit} tournoi={k ? m.tour || m.tournoi : m.tournoi} quand={quand(m.t, etat.maintenant)} marque={m.parie ? 'parié' : ''} noms={[m.x.nom, m.y.nom]} nom="{m.x.nom} contre {m.y.nom}" lignes={[['Cote', cote(m.x.prix)], ['Prédiction', cote(m.x.juste)]]} pied={[['Marge', pourcent(m.x.marge), m.x.ok ? 'v' : '']]} ouvrir={() => etat.ouvrir(m, L)} />{/each}</div></section>
    {:else}<div class="ct rien"><p>{vue === 'prendre' ? 'Tout ce qui valait le coup est déjà parié.' : 'Aucun match avec ces filtres.'}</p></div>{/each}
    <Suite reste={L.length - n} plus={() => (n += 30)} />
  {/if}
</div>

<style>
  .rien { padding: 26px; } .maj { margin-left: auto; } .champ { height: 42px; border-radius: 99px; background: var(--carte); width: 240px; } @media (max-width: 900px) { .outils { flex-wrap: wrap; } .maj { margin: 0; order: 3; } .champ { width: 100%; height: 46px; } }
</style>
