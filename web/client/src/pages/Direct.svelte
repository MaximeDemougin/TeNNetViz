<script>
  // Ce qui se joue maintenant. Une ligne par match, et seule la case qui vient
  // de changer s'allume.
  import FicheDirect from '../composants/FicheDirect.svelte';
  import Icone from '../composants/Icone.svelte';
  import { direct } from '../lib/api.js';
  import { etat } from '../lib/etat.svelte.js';
  import { NBSP, cote, heure, instant, nombre, pluriel, ton } from '../lib/format.js';
  let d = $state.raw(null), erreur = $state(''), ouvert = $state(''), miens = $state(false), neufs = $state.raw(new Set());
  const cases = (r) => new Map(r.en_cours.flatMap((m) => m.joueurs.flatMap((j, i) => [['back', j.back], ['lay', j.lay], ['point', j.point], ['jeux', j.jeux.join()]].map(([k, v]) => [`${m.event_id}${i}${k}`, v]))));
  async function relire() {
    try {
      const r = await direct(), avant = d && cases(d);
      neufs = avant ? new Set([...cases(r)].filter(([k, v]) => avant.has(k) && avant.get(k) !== v).map(([k]) => k)) : new Set();
      d = r; erreur = '';
    } catch (x) { erreur = x.message; }
  }
  $effect(() => { relire(); const t = setInterval(() => !document.hidden && relire(), 15_000); return () => clearInterval(t); });
  const tous = $derived([...(d?.en_cours ?? []), ...(d?.finis ?? [])]), choisi = $derived(tous.find((m) => m.event_id === ouvert) ?? null), engage = (m) => m.joueurs.some((j) => j.engage);
  const cours = $derived((d?.en_cours ?? []).filter((m) => !miens || engage(m))), nb = $derived((d?.en_cours ?? []).filter(engage).length), cash = $derived((d?.en_cours ?? []).flatMap((m) => m.joueurs).reduce((a, j) => a + (j.cash_out ?? 0), 0));
  const ranger = (l) => { const G = new Map(); for (const m of l) { const k = `${m.competition}, ${m.tournoi}`; if (!G.has(k)) G.set(k, { circuit: /double/i.test(m.competition) ? 'Doubles' : /wta/i.test(m.competition) ? 'WTA' : 'ATP', competition: m.competition, tournoi: m.tournoi, liste: [] }); G.get(k).liste.push(m); } return [...G.values()]; };
</script>

<div class="page">
  <h1>En direct</h1>
  {#if erreur}<p class="vide" role="alert">{erreur}</p>{/if}
  {#if !d}{#if !erreur}<p class="vide">Lecture des matchs…</p>{/if}
  {:else}
    {#if d.etat}<p class="etat {d.etat.niveau}" role="alert"><Icone nom="alerte" taille={20} /><span><b>{d.etat.titre}</b> {d.etat.detail}</span></p>{/if}
    <section><div class="ligne tete"><p><b class="blanc">{pluriel(d.en_cours.length, 'match')}</b> en cours{#if nb && !etat.unites}, {nb} avec ton argent, cash-out <b class={ton(cash)}>{nombre(cash, 2, true)}{NBSP}€</b>{/if}</p>{#if nb}<div class="puces"><button type="button" aria-pressed={miens} onclick={() => (miens = !miens)}>Mes paris seulement</button></div>{/if}<span class="discret fin">lu à {d.a.slice(11, 19)}, toutes les 15 s</span></div>
      {#each ranger(cours) as g (g.competition + g.tournoi)}{@render tournoi(g, false)}{:else}<p class="vide">{miens ? 'Aucun de tes paris ne se joue en ce moment.' : 'Aucun match en cours.'}</p>{/each}</section>
    {#if d.finis.length}<section><h2>Terminés</h2>{#each ranger(d.finis) as g (g.competition + g.tournoi)}{@render tournoi(g, true)}{/each}</section>{/if}
  {/if}
</div>
{#if choisi}<FicheDirect match={choisi} fermer={() => (ouvert = '')} />{/if}

{#snippet tournoi(g, fini)}
  <div class="tournoi {g.circuit}"><h3><span class="c">{g.competition}</span> {g.tournoi}<span class="cols">{#if !fini}<i>back</i><i>lay</i>{/if}</span></h3>
    {#each g.liste as m (m.event_id)}<button type="button" class={{ mien: engage(m) && !etat.unites }} onclick={() => (ouvert = m.event_id)}>
      <span class="hr">{m.debut ? heure(instant(m.debut)) : ''}{#if m.morts.length && !fini}<em title="Ces flux ne se mettent plus à jour">figé : {m.morts.join(', ')}</em>{:else if m.cotes_seules}<em>cotes seules</em>{/if}</span>
      {#each m.joueurs as j, i (i)}<span class="j" style:grid-row={i + 1}><span class="n">{#if j.sert && !fini}<i class="sv" title="au service"></i>{/if}{j.nom}{#if j.bp && !fini}<em class="bp">balle de break</em>{/if}</span>
        <span class="jx">{#each j.jeux as n, k (k)}<b class={{ la: k === j.jeux.length - 1 && !fini, neuf: k === j.jeux.length - 1 && neufs.has(`${m.event_id}${i}jeux`), pris: fini && +n > +m.joueurs[1 - i].jeux[k] }}>{n}</b>{/each}</span><b class={['pt', { neuf: neufs.has(`${m.event_id}${i}point`) }]}>{fini ? '' : j.point}</b>
        <b class={['px back', j.mvt_back, { neuf: neufs.has(`${m.event_id}${i}back`) }]}>{fini ? '' : cote(j.back)}</b><b class={['px lay', j.mvt_lay, { neuf: neufs.has(`${m.event_id}${i}lay`) }]}>{fini ? '' : cote(j.lay)}</b>
        <span class="ar">{#if j.engage && !etat.unites}<small>{nombre(j.engage, 2)}{NBSP}€</small>{#if j.cash_out !== null}<b class={ton(j.cash_out)}>{nombre(j.cash_out, 2, true)}{NBSP}€</b>{/if}{/if}</span></span>{/each}</button>{/each}</div>
{/snippet}

<style>
  .tete { margin-bottom: 14px; color: var(--e2); } .blanc { color: var(--encre); } .fin { margin-left: auto; } h2 { margin-bottom: 12px; }
  .etat { display: flex; gap: 12px; padding: 12px 16px; border-radius: 10px; border: 1px solid color-mix(in srgb, var(--ambre) 45%, transparent); background: rgb(251 191 36 / 0.08); } .etat :global(svg) { color: var(--ambre); margin-top: 2px; } .etat.agir { border-color: color-mix(in srgb, var(--rouge) 50%, transparent); background: rgb(240 96 95 / 0.09); } .etat.agir :global(svg) { color: var(--rouge); }
  .tournoi { border: 1px solid var(--trait); border-radius: 12px; overflow: hidden; margin-bottom: 14px; background: var(--carte); } .tournoi h3 { display: flex; gap: 8px; padding: 9px 16px; font-weight: 400; font-size: 16px; color: var(--e2); border-bottom: 1px solid var(--trait); } .cols { margin-left: auto; display: flex; gap: 8px; margin-right: 122px; } .cols i { width: 56px; text-align: center; font-style: normal; font-size: 15px; }
  button:not(.puces button) { display: grid; grid-template-columns: 82px minmax(0, 1fr); gap: 3px 10px; align-items: center; width: 100%; padding: 9px 16px; } .tournoi button + button { border-top: 1px solid var(--trait); } .tournoi button:hover { background: var(--leve); } .mien { box-shadow: inset 3px 0 var(--ambre); }
  .hr { grid-row: 1 / 3; color: var(--e2); display: grid; } .hr em { font-size: 14px; color: var(--ambre); } em { font-style: normal; }
  .j { grid-column: 2; display: grid; grid-template-columns: minmax(0, 1fr) auto 34px 56px 56px 110px; gap: 0 8px; align-items: center; min-height: 28px; } .n { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-size: 17px; } .sv { display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: #d9f24b; margin-right: 8px; vertical-align: 1px; } .bp { margin-left: 10px; font-size: 14px; color: #0f1014; background: var(--ambre); border-radius: 5px; padding: 0 7px; }
  .jx { display: flex; } .jx b { width: 24px; text-align: center; font-weight: 400; color: var(--e2); border-radius: 5px; } .jx .la, .jx .pris { color: #fff; font-weight: 700; } .pt { text-align: center; color: var(--vert); border-radius: 5px; } .px { text-align: center; border-radius: 6px; line-height: 26px; } .back { background: rgb(96 165 250 / 0.17); color: #a5cbfd; } .lay { background: rgb(244 114 182 / 0.15); color: #f8afd4; } .hausse::after, .baisse::after { font-size: 10px; margin-left: 3px; vertical-align: 2px; } .hausse::after { content: '▲'; } .baisse::after { content: '▼'; } .px:empty { background: none; }
  .ar { display: flex; justify-content: flex-end; gap: 9px; align-items: baseline; white-space: nowrap; } .neuf { animation: neuf 2.2s ease-out; } @keyframes neuf { 0%, 30% { background: rgb(251 191 36 / 0.5); color: #fff; } }
  @media (max-width: 900px) { .cols { display: none; } button:not(.puces button) { grid-template-columns: minmax(0, 1fr); padding: 10px 12px; gap: 2px; } .hr { grid-row: auto; display: flex; gap: 10px; font-size: 15px; } .j { grid-row: auto !important; grid-column: 1; grid-template-columns: minmax(0, 1fr) auto 26px 48px 48px; gap: 0 5px; } .jx b { width: 19px; } .ar { grid-column: 1 / -1; justify-content: flex-start; } .ar:empty { display: none; } .bp { margin-left: 6px; font-size: 13px; padding: 0 5px; } .n { font-size: 16px; } .fin { margin-left: 0; } .px { font-size: 15px; } }
</style>
