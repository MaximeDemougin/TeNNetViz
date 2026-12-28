<script>
  // Ce qui se joue maintenant, tournoi par tournoi. Seule la case qui vient de
  // changer s'allume.
  import DirectCorps from '../composants/DirectCorps.svelte';
  import FicheDirect from '../composants/FicheDirect.svelte';
  import Tournoi from '../composants/Tournoi.svelte';
  import { direct } from '../lib/api.js';
  import { large } from '../lib/ecran.svelte.js';
  import { etat } from '../lib/etat.svelte.js';
  import { NBSP, cote, heure, instant, nombre, pluriel, ton } from '../lib/format.js';
  let d = $state.raw(etat.direct), erreur = $state(''), ouvert = $state(''), neufs = $state.raw(new Set()), seuls = $state(false);
  const cases = (r) => new Map(r.en_cours.flatMap((m) => m.joueurs.flatMap((j, i) => [['back', j.back], ['lay', j.lay], ['point', j.point], ['jeux', j.jeux.join()]].map(([k, v]) => [`${m.event_id}${i}${k}`, v]))));
  async function relire() {
    try {
      const r = await direct(), avant = d && cases(d);
      neufs = avant ? new Set([...cases(r)].filter(([k, v]) => avant.has(k) && avant.get(k) !== v).map(([k]) => k)) : new Set();
      d = r; etat.direct = r; erreur = '';
    } catch (x) { erreur = x.message; }
  }
  $effect(() => { relire(); const t = setInterval(() => !document.hidden && relire(), 15_000); return () => clearInterval(t); });
  const engage = (m) => m.joueurs.some((j) => j.engage), miens = $derived((d?.en_cours ?? []).filter(engage)), tous = $derived([...(d?.en_cours ?? []), ...(d?.finis ?? [])]);
  const sortie = (m) => { const l = m.joueurs.filter((j) => j.engage && j.cash_out !== null); return l.length ? l.reduce((a, j) => a + j.cash_out, 0) : null; }, cash = $derived(miens.reduce((a, m) => a + (sortie(m) ?? 0), 0)), mise = (m) => m.joueurs.reduce((a, j) => a + (j.engage ?? 0), 0);
  const circuit = (m) => (/double/i.test(m.competition) ? 'Doubles' : /wta/i.test(m.competition) ? 'WTA' : 'ATP');
  const ranger = (l) => { const G = new Map(); for (const m of l) { const k = m.competition + m.tournoi; if (G.has(k)) G.get(k).push(m); else G.set(k, [m]); } return [...G.values()]; };
  const vus = $derived(seuls ? miens : [...(d?.en_cours ?? [])].sort((a, b) => engage(b) - engage(a))), choisi = $derived(tous.find((m) => m.event_id === ouvert) ?? (large.current ? vus[0] ?? d?.finis[0] : null) ?? null);
</script>

{#snippet liste(l, fini)}{#each ranger(l) as g (g[0].event_id)}<Tournoi nom={g[0].tournoi} circuit={g[0].competition}>{#if !fini}<span class="tetes"><i>back</i><i>lay</i></span>{/if}</Tournoi>
  {#each g as m (m.event_id)}<button type="button" class={['match', circuit(m), { choisi: large.current && m === choisi }]} aria-pressed={large.current ? m === choisi : undefined} onclick={() => (ouvert = m.event_id)}>
    <span class="h">{m.debut ? heure(instant(m.debut)) : ''}{#if fini}<small>fini</small>{:else}<b>{m.joueurs[0].jeux.length}{m.joueurs[0].jeux.length > 1 ? 'e' : 'er'} set</b>{/if}</span>
    <span class="lignes">{#each m.joueurs as j, i (i)}<span class="l"><i class={{ sert: j.sert && !fini }}></i><b class={['n', { perdu: fini && +j.jeux.at(-1) < +m.joueurs[1 - i].jeux.at(-1) }]}>{j.nom}</b>{#if j.engage && !etat.unites}<i class="mien" title="Ton argent est ici"></i>{/if}{#if j.bp && !fini}<em>balle de break</em>{/if}
      <span class="jx tab">{#each j.jeux as n, k (k)}<b class={{ w: k === j.jeux.length - 1 ? !fini || +n > +m.joueurs[1 - i].jeux[k] : +n > +m.joueurs[1 - i].jeux[k], neuf: k === j.jeux.length - 1 && neufs.has(`${m.event_id}${i}jeux`) }}>{n}</b>{/each}<b class={['pt', { neuf: neufs.has(`${m.event_id}${i}point`) }]}>{fini ? '' : j.point}</b></span>
      {#if !fini}<b class={['px back tab', j.mvt_back, { neuf: neufs.has(`${m.event_id}${i}back`) }]}>{cote(j.back)}</b><b class={['px lay tab', j.mvt_lay, { neuf: neufs.has(`${m.event_id}${i}lay`) }]}>{cote(j.lay)}</b>{/if}</span>{/each}</span>
    <span class="fin tab">{#if !etat.unites && engage(m)}<small>{nombre(mise(m), 2)}{NBSP}€</small>{#if sortie(m) !== null}<b class={ton(sortie(m))}>{nombre(sortie(m), 2, true)}{NBSP}€</b>{/if}{:else if m.morts.length && !fini}<small class="a" title="Ces flux ne bougent plus">figé : {m.morts.join(', ')}</small>{:else if m.cotes_seules}<small class="a">cotes seules</small>{:else if !fini}<span class="flux" title="Tous les flux répondent">{#each m.fraicheur as f, k (k)}<i class={f.etat}></i>{/each}</span>{/if}</span></button>{/each}{/each}{/snippet}

<div class="tout">
  <div class="nav2"><h1>En direct</h1>{#if d}<p class="discret">{pluriel(d.en_cours.length, 'match')} en cours, lu à {d.a.slice(11, 19)}</p>{/if}{#if miens.length}<button type="button" class="p" aria-pressed={seuls} onclick={() => (seuls = !seuls)}>Mes paris<small>{miens.length}</small></button>{/if}</div>
  {#if erreur}<div class="ct rien" role="alert">{erreur}</div>{/if}
  {#if d?.etat}<div class="ct etat {d.etat.niveau}" role="alert"><b>{d.etat.titre}</b><p>{d.etat.detail}</p></div>{/if}
  {#if miens.length && !etat.unites}<div class="ct mise"><span>Ton argent en jeu<b class="a">{nombre(miens.reduce((a, m) => a + mise(m), 0), 2)}{NBSP}€</b></span><span>En sortant maintenant<b class={ton(cash)}>{nombre(cash, 2, true)}{NBSP}€</b></span></div>{/if}
  {#if d}<div class="avec"><div>
      <div class="ct"><header><h2>{seuls ? 'Mes paris en direct' : 'En ce moment'}</h2></header>{@render liste(vus, false)}{#if !vus.length}<p class="rien">{seuls ? 'Aucun de tes paris ne se joue en ce moment.' : 'Aucun match en cours.'}</p>{/if}</div>
      {#if d.finis.length}<div class="ct"><header><h2>Terminés</h2></header>{@render liste(d.finis, true)}</div>{/if}
    </div>{#if large.current && choisi}<aside class="ct panneau" aria-label="Le match choisi"><DirectCorps match={choisi} /></aside>{/if}</div>
  {:else if !erreur}<div class="ct rien">Lecture des matchs…</div>{/if}
</div>
{#if !large.current && ouvert && choisi}<FicheDirect match={choisi} fermer={() => (ouvert = '')} />{/if}

<style>
  .rien { padding: 16px 18px; color: var(--e2); } .p small { opacity: 0.75; } .etat { padding: 13px 18px; box-shadow: inset 3px 0 var(--ambre); } .etat.agir { box-shadow: inset 3px 0 var(--rouge); } .etat p { color: var(--e2); } .mise { display: flex; flex-wrap: wrap; gap: 8px 34px; padding: 13px 18px; } .mise span { color: var(--e2); } .mise b { font-size: 18px; margin-left: 10px; }
  .tetes { display: flex; gap: 6px; margin-right: 100px; color: var(--e3); font-size: 13px; font-weight: 600; } .tetes i { width: 56px; text-align: center; font-style: normal; } .avec > div > .ct > :global(div:not(:first-of-type)) { border-top: 1px solid var(--trait); }
  .match { display: grid; grid-template-columns: 58px minmax(0, 1fr) 90px; gap: 0 10px; align-items: center; width: 100%; padding: 8px 18px; transition: background 0.2s; } .match:hover { background: #1d212a; } .choisi, .choisi:hover { background: #1f232c; } .h { display: grid; font-size: 13px; color: var(--e2); line-height: 1.5; } .h b { color: #ff7b78; } .lignes { display: grid; gap: 3px; } .l { display: flex; align-items: center; gap: 8px; min-height: 26px; } .l > i { width: 7px; height: 7px; border-radius: 50%; flex: none; } .sert { background: #d9f24b; } .l .mien { background: var(--ambre); } .n { font-size: 16px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; } .perdu { color: var(--e2); font-weight: 500; } em { font-style: normal; font-size: 12.500px; font-weight: 700; color: #0c0e12; background: var(--ambre); border-radius: 5px; padding: 0 6px; white-space: nowrap; }
  .jx { margin-left: auto; display: flex; font-size: 16px; } .jx b { width: 21px; text-align: center; font-weight: 500; color: var(--e3); border-radius: 5px; } .jx .w { color: var(--encre); font-weight: 700; } .jx .pt { width: 32px; color: var(--vert); font-weight: 700; } .px { width: 56px; text-align: center; border-radius: 7px; line-height: 25px; font-weight: 600; margin-left: -2px; } .back { background: rgb(91 155 250 / 0.17); color: #a9cbfd; } .lay { background: rgb(236 95 165 / 0.16); color: #f7add0; } .hausse::after, .baisse::after { font-size: 9px; margin-left: 2px; vertical-align: 2px; } .hausse::after { content: '▲'; } .baisse::after { content: '▼'; }
  .fin { display: grid; justify-items: end; gap: 2px; white-space: nowrap; } .fin small { font-size: 13px; } .flux { display: flex; gap: 4px; } .flux i { width: 7px; height: 7px; border-radius: 50%; background: var(--e3); } .flux .frais { background: var(--vert); } .flux .perime { background: var(--rouge); } .neuf { animation: neuf 2.2s ease-out; } @keyframes neuf { 0%, 30% { background: rgb(251 191 36 / 0.5); color: #fff; } }
  @media (max-width: 900px) { .nav2 p { width: 100%; order: 3; } .match { grid-template-columns: 46px minmax(0, 1fr); padding: 10px 14px; gap: 2px 8px; } .fin { grid-column: 2; display: flex; justify-content: flex-start; gap: 10px; } .fin:empty, .flux { display: none; } .tetes { margin-right: 0; gap: 4px; } .tetes i, .px { width: 46px; } .px { font-size: 14px; } .px::after { display: none; } .jx b { width: 16px; } .jx .pt { width: 25px; } .n { font-size: 15px; } .l { gap: 5px; } em { font-size: 0; width: 8px; height: 8px; padding: 0; border-radius: 50%; flex: none; } }
</style>
