<script>
  import Bascule from '../composants/Bascule.svelte';
  import Choix from '../composants/Choix.svelte';
  import { sansAccents } from '../lib/calculs.js';
  import { etat } from '../lib/etat.svelte.js';
  import { borner, cote, heure, instant, nombre, pluriel, pourcent, quand } from '../lib/format.js';
  let circuits = $state.raw([]), seules = $state(true), minimum = $state(0), ordre = $state('tournoi'), q = $state('');
  const M = $derived((etat.suivi.a_venir ?? []).map((m) => ({ ...m, t: instant(m.quand), marge: Math.max(m.a.marge ?? -99, m.b.marge ?? -99), ok: m.a.ok || m.b.ok, texte: sansAccents(`${m.a.nom} ${m.b.nom} ${m.tournoi}`) })));
  const base = $derived(M.filter((m) => (!circuits.length || circuits.includes(m.circuit)) && m.texte.includes(sansAccents(q.trim())))), V = $derived(base.filter((m) => (!seules || m.ok) && m.marge >= minimum)), O = $derived(base.filter((m) => m.ok));
  const groupes = $derived(ordre === 'tournoi' ? [...new Set(V.map((m) => m.tournoi))].map((t) => ({ nom: t, liste: V.filter((m) => m.tournoi === t) })) : [{ nom: ordre === 'marge' ? 'Les plus fortes marges d’abord' : 'Dans l’ordre du jour', liste: ordre === 'marge' ? [...V].sort((a, b) => b.marge - a.marge) : V }]);
  const teinte = (v) => (v > 10 ? 'var(--violet)' : v > etat.suivi.marge_min ? '#3cc7a8' : v > 0 ? 'var(--ambre)' : 'var(--rouge)');
</script>

<div class="page">
  <h1>Matchs à venir</h1>
  {#if etat.suivi.a_venir === null}<p class="vide">Les matchs à venir sont illisibles pour l'instant. Le reste du site n'est pas touché.</p>
  {:else}
  <section>
    <div class="ligne"><input class="champ" type="search" placeholder="Joueur ou tournoi" aria-label="Chercher un joueur ou un tournoi" bind:value={q} />
      <div class="puces">{#each ['ATP', 'WTA', 'Doubles'] as k (k)}<button type="button" aria-pressed={circuits.includes(k)} onclick={() => (circuits = circuits.includes(k) ? circuits.filter((x) => x !== k) : [...circuits, k])}>{k} {M.filter((m) => m.circuit === k).length}</button>{/each}</div>
      <Bascule bind:allume={seules}>Opportunités seulement</Bascule>
      <label>Marge minimum <input type="range" min="-10" max="20" step="1" bind:value={minimum} /><b>{pourcent(minimum, 0)}</b></label></div>
    <dl><div><dt>Matchs</dt><dd>{base.length}</dd></div><div><dt>Avec opportunité</dt><dd class="v">{O.length}</dd></div><div><dt>Pas encore pariées</dt><dd class="a">{O.filter((m) => !m.parie).length}</dd></div><div><dt>Marge moyenne</dt><dd>{O.length ? pourcent(O.reduce((a, m) => a + m.marge, 0) / O.length) : '—'}</dd></div></dl>
    <p class="phrase">Une opportunité : plus de {nombre(etat.suivi.marge_min)} % de marge, commission OrbitX déduite, sur une cote juste que le robot accepte. Cotes lues à {heure(instant(etat.suivi.cotes_maj))}.</p>
  </section>
  <section><Choix nom="Ranger" options={[['tournoi', 'Par tournoi'], ['heure', 'Par heure'], ['marge', 'Par marge']]} bind:valeur={ordre} />
    {#each groupes.filter((g) => g.liste.length) as g (g.nom)}<details open><summary><b>{g.nom}</b>, {pluriel(g.liste.length, 'match')}{#if !seules}, {g.liste.filter((m) => m.ok).length} avec opportunité{/if}</summary>
      <div class="cartes">{#each g.liste as m (m.id)}<button type="button" class={[m.circuit, { ok: m.ok }]} onclick={() => (etat.fiche = m)}>
        <span class="h"><span class="c">{m.circuit}</span><span>{ordre === 'tournoi' ? [m.surface, m.tour].filter(Boolean).join(', ') : m.tournoi}</span>{#if m.parie}<em>parié</em>{/if}<b>{quand(m.t, etat.maintenant)}</b></span>
        <span class="vs">{#each [m.a, m.b] as p, i (i)}<span class={['j', { ok: p.ok }]}><b class="n">{p.nom}</b><span>Préd. <b>{cote(p.juste)}</b></span><span>Cote <b>{cote(p.prix)}</b></span><i style:--k={teinte(p.marge)} style:--l="{borner(((p.marge ?? -20) + 20) * 2.5, 0, 100)}%">{pourcent(p.marge)}</i></span>{/each}</span></button>{/each}</div></details>
    {:else}<p class="vide">Aucun match avec ces réglages. {#if seules}<button type="button" class="bt" onclick={() => { seules = false; minimum = -10; q = ''; circuits = []; }}>Voir tous les matchs</button>{/if}</p>{/each}
  </section>
  {/if}
</div>

<style>
  .champ { width: 210px; } label { display: flex; align-items: center; gap: 10px; color: var(--e2); } label input { width: 130px; } label b { color: var(--vert); min-width: 48px; }
  dl { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin: 18px 0 8px; } dt { color: var(--e2); } dd { font-size: 30px; line-height: 1.2; }
  details { border: 1px solid var(--trait); border-radius: 12px; margin-top: 14px; background: rgb(255 255 255 / 0.015); } summary { cursor: pointer; padding: 11px 16px; color: var(--e2); } summary b { color: var(--encre); }
  .cartes { display: grid; grid-template-columns: repeat(auto-fill, minmax(290px, 1fr)); gap: 14px; padding: 4px 14px 14px; } .cartes button { background: linear-gradient(160deg, #14161d, #1b1d26); border: 1px solid var(--trait); border-radius: 14px; padding: 12px 14px; display: grid; align-content: start; gap: 9px; } .cartes button:hover { border-color: var(--trait2); } .cartes button.ok { border-color: rgb(50 178 150 / 0.5); }
  .h { display: flex; gap: 8px; color: var(--e2); font-size: 15px; white-space: nowrap; } .h span:nth-child(2) { overflow: hidden; text-overflow: ellipsis; } .h > b { margin-left: auto; color: var(--encre); } em { font-style: normal; font-size: 14px; line-height: 20px; padding: 0 7px; border-radius: 5px; background: rgb(251 191 36 / 0.16); color: var(--ambre); margin-left: auto; } em + b { margin-left: 0 !important; } .vs { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
  .j { border: 1px solid var(--trait); border-radius: 10px; padding: 8px 11px 10px; display: grid; } .j.ok { background: rgb(50 178 150 / 0.11); border-color: rgb(50 178 150 / 0.4); } .j > span { display: flex; justify-content: space-between; color: var(--e2); font-size: 15px; } .j > span b { color: var(--encre); font-size: 16px; } .n { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  i { justify-self: start; margin-top: 6px; border-radius: 99px; padding: 0 10px; font-style: normal; font-weight: 600; font-size: 15px; color: #0d0e12; background: var(--k); }
  @media (max-width: 900px) { dl { grid-template-columns: 1fr 1fr; gap: 10px; } dd { font-size: 26px; } .champ { width: 100%; } label { width: 100%; } label input { flex: 1; } .cartes { padding: 2px 10px 10px; grid-template-columns: minmax(0, 1fr); } }
</style>
