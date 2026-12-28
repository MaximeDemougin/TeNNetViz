<script>
  // Les matchs a venir, en cartes eux aussi : le joueur que le modele prefere au
  // prix du marche, et la marge dans le cadre. L'autre camp est dans la fiche.
  import Billet from '../composants/Billet.svelte';
  import Deroulant from '../composants/Deroulant.svelte';
  import Faits from '../composants/Faits.svelte';
  import Segments from '../composants/Segments.svelte';
  import Suite from '../composants/Suite.svelte';
  import { sansAccents } from '../lib/calculs.js';
  import { etat } from '../lib/etat.svelte.js';
  import { cote, heure, instant, nombre, pluriel, pourcent, quand, uniques } from '../lib/format.js';
  const K = ['ATP', 'WTA', 'Doubles'];
  let garde = $state.raw([]), vue = $state('ok'), ordre = $state('tournoi'), mini = $state(-99), q = $state(''), n = $state(30);
  const M = $derived(uniques(etat.suivi.a_venir ?? [], (m) => m.id).map((m) => { const [x, y] = (m.a.marge ?? -99) >= (m.b.marge ?? -99) ? [m.a, m.b] : [m.b, m.a]; return { ...m, x, y, t: instant(m.quand), marge: x.marge ?? -99, ok: m.a.ok || m.b.ok, texte: sansAccents(`${m.a.nom} ${m.b.nom} ${m.tournoi}`) }; }));
  const base = $derived(M.filter((m) => (!garde.length || garde.includes(m.circuit)) && m.texte.includes(sansAccents(q.trim())) && m.marge >= mini)), O = $derived(base.filter((m) => m.ok)), libres = $derived(O.filter((m) => !m.parie)), V = $derived({ prendre: libres, ok: O, tous: base }[vue]);
  const tournoi = (m) => m.tournoi + m.circuit, rang = $derived(new Map([...V].reverse().map((m) => [tournoi(m), m.t || 9e15])));
  const L = $derived(ordre === 'marge' ? [...V].sort((a, b) => b.marge - a.marge) : ordre === 'heure' ? V : [...V].sort((a, b) => rang.get(tournoi(a)) - rang.get(tournoi(b)) || tournoi(a).localeCompare(tournoi(b)) || a.t - b.t));
  $effect.pre(() => { V; n = 30; });
  const groupes = $derived.by(() => { const G = new Map(); for (const m of L.slice(0, n)) { const k = ordre === 'tournoi' ? tournoi(m) : ''; if (!G.has(k)) G.set(k, []); G.get(k).push(m); } return [...G]; }), haut = $derived(O.reduce((a, m) => (!a || m.marge > a.marge ? m : a), null));
</script>

<div class="tout">
  <div class="nav2"><h1>Matchs à venir</h1><div class="rangee">{#each K as k (k)}<button type="button" class="p {k}" aria-pressed={garde.includes(k)} onclick={() => (garde = garde.includes(k) ? garde.filter((x) => x !== k) : [...garde, k])}><i></i>{k}</button>{/each}
    <Deroulant nom="Marge minimum" classe={mini > -99 ? 'p on' : 'p'} fleche={14} valeur={mini} options={[[-99, 'Toutes les marges'], [0, 'Marge positive'], [2, '2 % et plus'], [5, '5 % et plus'], [10, '10 % et plus']]} changer={(v) => (mini = v)}>{mini > -99 ? (mini ? `${mini} % et plus` : 'Positive') : 'Marge'}</Deroulant>
    <Deroulant nom="Ranger" classe="p" fleche={14} valeur={ordre} options={[['tournoi', 'Par tournoi'], ['heure', 'Par heure'], ['marge', 'Par marge']]} changer={(v) => (ordre = v)}>{{ tournoi: 'Par tournoi', heure: 'Par heure', marge: 'Par marge' }[ordre]}</Deroulant></div></div>
  {#if etat.suivi.a_venir === null}<div class="ct rien"><p>Les matchs à venir sont illisibles pour l’instant. Le reste du site n’est pas touché.</p></div>
  {:else}
    <Faits faits={[{ v: nombre(O.length), t: `${O.length > 1 ? 'opportunités' : 'opportunité'} sur ${pluriel(base.length, 'match')}`, ton: O.length ? 'v' : '' }, { v: nombre(libres.length), t: 'encore à prendre', ton: libres.length ? 'a' : '' }, haut && { v: pourcent(haut.marge), t: `au mieux, ${haut.x.nom}`, clic: () => (etat.fiche = haut) }, { avant: 'cotes lues à', v: heure(instant(etat.suivi.cotes_maj)) }]} />
    <div class="rangee outils"><Segments nom="Matchs" options={[['ok', 'Opportunités'], ['prendre', 'À prendre'], ['tous', 'Tous']]} valeur={vue} changer={(v) => (vue = v)} /><input class="champ" type="search" placeholder="Joueur ou tournoi" aria-label="Chercher un joueur ou un tournoi" bind:value={q} /></div>
    {#each groupes as [k, l] (k)}<section class={k && l[0].circuit}>{#if k}<div class="groupe"><h2><i></i>{l[0].tournoi}<small>{[l[0].circuit, l[0].surface?.toLowerCase()].filter(Boolean).join(', ')}</small></h2></div>{/if}
      <div class="billets">{#each l as m (m.cle)}<Billet point={!k} circuit={m.circuit} tournoi={k ? m.tour || m.tournoi : m.tournoi} quand={quand(m.t, etat.maintenant)} marque={m.parie ? 'parié' : ''} noms={[m.x.nom, m.y.nom]} nom="{m.x.nom} contre {m.y.nom}" lignes={[['Cote', cote(m.x.prix)], ['Prédiction', cote(m.x.juste)]]} pied={[['Marge', pourcent(m.x.marge), !m.x.ok ? '' : m.x.marge >= 10 ? 'violet' : 'v']]} ouvrir={() => (etat.fiche = m)} />{/each}</div></section>
    {:else}<div class="ct rien"><p>{vue === 'prendre' ? 'Tout ce qui valait le coup est déjà parié.' : 'Aucun match avec ces filtres.'}</p></div>{/each}
    <Suite reste={L.length - n} plus={() => (n += 30)} />
  {/if}
</div>

<style>
  .rien { padding: 26px; } .outils { justify-content: space-between; } .champ { height: 42px; border-radius: 99px; background: var(--carte); width: 240px; } @media (max-width: 900px) { .outils { flex-wrap: wrap; } .champ { width: 100%; height: 46px; } }
</style>
