<script>
  // Ce qui se joue maintenant, tournoi par tournoi. Seule la case qui vient de
  // changer s'allume.
  import Emo from '../composants/Emo.svelte';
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

{#snippet liste(l, fini)}{#each ranger(l) as g (g[0].event_id)}<div class="gt"><Tournoi nom={g[0].tournoi} circuit={g[0].competition} /></div>
  {#each g as m (m.event_id)}<button type="button" class={['match', circuit(m), { choisi: large.current && m === choisi }]} aria-pressed={large.current ? m === choisi : undefined} onclick={() => (ouvert = m.event_id)}>
    <span class="h">{fini ? 'fini' : `${m.joueurs[0].jeux.length}${m.joueurs[0].jeux.length > 1 ? 'e' : 'er'} set`}</span>
    <span class="lignes">{#each m.joueurs as j, i (i)}<span class="l"><b class={['n', { perdu: fini && +j.jeux.at(-1) < +m.joueurs[1 - i].jeux.at(-1) }]}>{j.nom}</b>{#if j.sert && !fini}<i class="sert"></i>{/if}{#if j.bp && !fini}<em>break</em>{/if}
      <span class="jx tab">{#each j.jeux as n, k (k)}<b class={{ w: k === j.jeux.length - 1 ? !fini || +n > +m.joueurs[1 - i].jeux[k] : +n > +m.joueurs[1 - i].jeux[k], neuf: k === j.jeux.length - 1 && neufs.has(`${m.event_id}${i}jeux`) }}>{n}</b>{/each}<b class={['pt', { neuf: neufs.has(`${m.event_id}${i}point`) }]}>{fini ? '' : j.point}</b></span>
      {#if !fini}<b class={['px tab', j.mvt_back, { neuf: neufs.has(`${m.event_id}${i}back`) }]}>{cote(j.back)}<small>{cote(j.lay)}</small></b>{/if}</span>{/each}</span>
    <span class="fin tab">{#if !etat.unites && engage(m) && sortie(m) !== null}<b class={ton(sortie(m))}>{nombre(sortie(m), 2, true)}{NBSP}€</b>{:else if m.morts.length && !fini}<small class="a">figé</small>{:else if m.cotes_seules}<small class="a">cotes seules</small>{/if}</span></button>{/each}{/each}{/snippet}

<div class="tout">
  <div class="nav2"><h1>En direct</h1>{#if d}<p class="discret">{pluriel(d.en_cours.length, 'match')}, lu à {d.a.slice(11, 19)}</p>{/if}{#if miens.length}<button type="button" class="p" aria-pressed={seuls} onclick={() => (seuls = !seuls)}>Mes paris{#if !etat.unites}<b class={ton(cash)}>{nombre(cash, 2, true)}{NBSP}€</b>{/if}</button>{/if}</div>
  {#if erreur}<div class="ct rien" role="alert">{erreur}</div>{/if}
  {#if d?.etat}<div class="ct etat {d.etat.niveau}" role="alert"><b>{d.etat.titre}</b><p>{d.etat.detail}</p></div>{/if}
  {#if d}<div class="avec"><div>
      <div class="ct"><header><h2><Emo de="En ce moment" />{seuls ? 'Mes paris en direct' : 'En ce moment'}</h2></header>{@render liste(vus, false)}{#if !vus.length}<p class="rien">{seuls ? 'Aucun de tes paris ne se joue en ce moment.' : 'Aucun match en cours.'}</p>{/if}</div>
      {#if d.finis.length}<div class="ct"><header><h2><Emo de="Terminés" />Terminés</h2></header>{@render liste(d.finis, true)}</div>{/if}
    </div>{#if large.current && choisi}<aside class="ct panneau" aria-label="Le match choisi"><DirectCorps match={choisi} /></aside>{/if}</div>
  {:else if !erreur}<div class="ct rien">Lecture des matchs…</div>{/if}
</div>
{#if !large.current && ouvert && choisi}<FicheDirect match={choisi} fermer={() => (ouvert = '')} />{/if}

<style>
  .rien { padding: 20px var(--bord); color: var(--e2); } .etat { padding: 18px var(--bord); box-shadow: inset 4px 0 var(--ambre); } .etat.agir { box-shadow: inset 4px 0 var(--rouge); } .etat p { color: var(--e2); } .avec > div > .ct { padding-bottom: 14px; } .ct > header { padding-bottom: 0; } .gt { padding: 0 12px; } .match { position: relative; display: grid; grid-template-columns: 62px minmax(0, 1fr) 92px; gap: 0 10px; align-items: center; width: calc(100% - 24px); margin: 0 12px; padding: 10px 12px; border-radius: 14px; transition: background 0.18s, opacity 0.25s; } .match::before { content: ''; position: absolute; left: 0; top: 50%; width: 4px; height: 0; border-radius: 5px; background: var(--c); transition: height 0.3s var(--souple), top 0.3s var(--souple); } .choisi { background: var(--choix); }
  .h { color: var(--e3); } .lignes { display: grid; gap: 2px; } .l { display: flex; align-items: center; gap: 10px; min-height: 29px; } .n { font-size: 17px; font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; } .perdu { color: var(--e2); font-weight: 400; } .sert { width: 8px; height: 8px; border-radius: 50%; flex: none; background: var(--balle); animation: sert 1.6s ease-in-out infinite; } @keyframes sert { 50% { translate: 0 -4px; } } em { font-style: normal; font-size: 15px; color: var(--ambre); }
  .jx { margin-left: auto; display: flex; font-size: 17px; } .jx b { width: 25px; text-align: center; font-weight: 400; color: var(--e3); border-radius: 5px; } .jx .w { color: var(--encre); font-weight: 600; } .jx .pt { width: 38px; color: var(--balle); font-weight: 600; } .px { position: relative; width: 64px; text-align: right; font-weight: 400; color: var(--e2); border-radius: 9px; } .px small { position: absolute; left: calc(100% + 12px); color: var(--lay); opacity: 0; translate: -6px; transition: opacity 0.2s, translate 0.3s var(--souple); } .hausse, .baisse { color: var(--encre); } .hausse::before, .baisse::before { position: absolute; left: 2px; color: var(--e3); font-size: 15px; } .hausse::before { content: '↑'; content: '↑' / ''; } .baisse::before { content: '↓'; content: '↓' / ''; } .fin { text-align: right; white-space: nowrap; transition: opacity 0.2s; } .neuf { animation: neuf 2.2s ease-out; } @keyframes neuf { 0%, 30% { background: color-mix(in srgb, var(--ambre) 55%, transparent); color: var(--encre); } }
  @media (hover: hover) { .ct:has(.match:hover) .match:not(:hover, .choisi) { opacity: 0.45; } .match:hover { background: var(--survol); } .match:hover::before { height: 40px; top: calc(50% - 20px); } .match:hover .px { color: var(--bleu-clair); } .match:hover .px small { opacity: 1; translate: 0; } .match:hover .fin small { opacity: 0; } }
  @media (max-width: 900px) { .nav2 p { width: 100%; order: 3; } .match { grid-template-columns: minmax(0, 1fr); width: calc(100% - 8px); margin: 0 4px; padding: 10px; } .h { display: none; } .px { width: 52px; } .px small { display: none; } .fin { text-align: left; } .fin:empty { display: none; } .gt { padding: 0 2px; } .jx b { width: 21px; } .jx .pt { width: 32px; } .l { gap: 7px; } }
</style>
