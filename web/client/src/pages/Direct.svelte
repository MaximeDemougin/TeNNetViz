<script>
  // Ce qui se joue maintenant. Seule la case qui vient de changer s'allume.
  import FicheDirect from '../composants/FicheDirect.svelte';
  import { direct } from '../lib/api.js';
  import { etat } from '../lib/etat.svelte.js';
  import { NBSP, cote, nombre, pluriel, ton } from '../lib/format.js';
  let d = $state.raw(null), erreur = $state(''), ouvert = $state(''), neufs = $state.raw(new Set());
  const cases = (r) => new Map(r.en_cours.flatMap((m) => m.joueurs.flatMap((j, i) => [['back', j.back], ['point', j.point], ['jeux', j.jeux.join()]].map(([k, v]) => [`${m.event_id}${i}${k}`, v]))));
  async function relire() {
    try {
      const r = await direct(), avant = d && cases(d);
      neufs = avant ? new Set([...cases(r)].filter(([k, v]) => avant.has(k) && avant.get(k) !== v).map(([k]) => k)) : new Set();
      d = r; erreur = '';
    } catch (x) { erreur = x.message; }
  }
  $effect(() => { relire(); const t = setInterval(() => !document.hidden && relire(), 15_000); return () => clearInterval(t); });
  const tous = $derived([...(d?.en_cours ?? []), ...(d?.finis ?? [])]), choisi = $derived(tous.find((m) => m.event_id === ouvert) ?? null), engage = (m) => m.joueurs.some((j) => j.engage), miens = $derived((d?.en_cours ?? []).filter(engage));
  const cash = $derived(miens.flatMap((m) => m.joueurs).reduce((a, j) => a + (j.cash_out ?? 0), 0)), circuit = (m) => (/double/i.test(m.competition) ? 'Doubles' : /wta/i.test(m.competition) ? 'WTA' : 'ATP');
  const sortie = (m) => { const l = m.joueurs.filter((j) => j.engage && j.cash_out !== null); return l.length ? l.reduce((a, j) => a + j.cash_out, 0) : null; };
  const groupes = $derived([['Avec ton argent', miens], [miens.length ? 'Les autres' : 'En ce moment', (d?.en_cours ?? []).filter((m) => !engage(m))], ['Terminés', d?.finis ?? [], true]].filter(([, l]) => l.length));
</script>

<div class="page">
  <section><h1>En direct</h1>
    {#if erreur}<p class="phrase dessous" role="alert">{erreur}</p>{/if}
    {#if d}<p class="phrase dessous">{d.en_cours.length ? `${pluriel(d.en_cours.length, 'match')} en cours` : 'Aucun match en cours'}{#if miens.length && !etat.unites}, <b>{miens.length}</b> avec ton argent. En sortant maintenant : <b class={ton(cash)}>{nombre(cash, 2, true)}{NBSP}€</b>{/if}.</p>{:else if !erreur}<p class="phrase dessous">Lecture des matchs…</p>{/if}
    {#if d?.etat}<p class="etat {d.etat.niveau}" role="alert"><i></i><span>{d.etat.titre}<small>{d.etat.detail}</small></span></p>{/if}</section>
  {#each groupes as [nom, liste, fini] (nom)}<section><h2>{nom}</h2>
    {#each liste as m (m.event_id)}<button type="button" class={['match', circuit(m)]} onclick={() => (ouvert = m.event_id)}>
      {#each m.joueurs as j, i (i)}<span class="n"><i class={{ sert: j.sert && !fini }}></i><b class={{ devant: fini && +j.jeux.at(-1) > +m.joueurs[1 - i].jeux.at(-1) }}>{j.nom}</b>{#if j.bp && !fini}<em>balle de break</em>{/if}</span>
        <span class="jx">{#each j.jeux as n, k (k)}<b class={{ la: k === j.jeux.length - 1 && !fini, neuf: k === j.jeux.length - 1 && neufs.has(`${m.event_id}${i}jeux`) }}>{n}</b>{/each}<b class={['pt', { neuf: neufs.has(`${m.event_id}${i}point`) }]}>{fini ? '' : j.point}</b></span>
        <span class={['k', { neuf: neufs.has(`${m.event_id}${i}back`) }]}>{fini ? '' : cote(j.back)}</span>{/each}
      <span class="bas"><span class="c">{m.competition}</span> {m.tournoi}{#if m.morts.length && !fini}<em class="a">figé : {m.morts.join(', ')}</em>{:else if m.cotes_seules}<em class="a">cotes seules</em>{/if}{#if !etat.unites}{#if sortie(m) !== null}<b class="{ton(sortie(m))} cash">{nombre(sortie(m), 2, true)}{NBSP}€</b>{/if}{/if}</span></button>{/each}</section>{/each}
</div>
{#if choisi}<FicheDirect match={choisi} fermer={() => (ouvert = '')} />{/if}

<style>
  .dessous { margin-top: 10px; } h2 { color: var(--e2); font-size: 17px; font-weight: 500; margin-bottom: 6px; } em { font-style: normal; font-size: 14px; }
  .etat { display: flex; gap: 12px; margin-top: 18px; } .etat i { width: 9px; height: 9px; margin-top: 8px; border-radius: 50%; background: var(--ambre); flex: none; } .etat.agir i { background: var(--rouge); } .etat small { display: block; }
  .match { display: grid; grid-template-columns: minmax(0, 1fr) auto 62px; gap: 5px 18px; align-items: center; width: calc(100% + 32px); margin-inline: -16px; padding: 15px 16px 14px; border-radius: 20px; transition: background 0.25s; } .match:hover { background: var(--leve); }
  .n { display: flex; align-items: center; gap: 10px; font-size: 19px; white-space: nowrap; } .n b { font-weight: 500; overflow: hidden; text-overflow: ellipsis; } .n i { width: 8px; height: 8px; border-radius: 50%; flex: none; } .n .sert { background: #d9f24b; } .n em { color: var(--ambre); } .devant { color: var(--vert); }
  .jx { display: flex; font-size: 20px; } .jx b { width: 28px; text-align: center; font-weight: 400; color: var(--e2); border-radius: 8px; } .jx .la { color: var(--encre); font-weight: 600; } .jx .pt { width: 38px; color: var(--vert); font-weight: 600; } .k { text-align: right; color: var(--e2); border-radius: 8px; } .bas { grid-column: 1 / -1; color: var(--e2); font-size: 15px; padding-left: 18px; display: flex; gap: 7px; } .cash { margin-left: auto; font-size: 16px; }
  .neuf { animation: neuf 2.2s ease-out; } @keyframes neuf { 0%, 30% { background: rgb(243 194 91 / 0.4); color: #fff; } }
  @media (max-width: 900px) { .match { width: calc(100% + 28px); margin-inline: -14px; padding-inline: 14px; gap: 4px 8px; grid-template-columns: minmax(0, 1fr) auto 48px; } .n { font-size: 17px; gap: 8px; } .jx { font-size: 18px; } .jx b { width: 21px; } .jx .pt { width: 30px; } .bas { flex-wrap: wrap; } .n em { font-size: 0; width: 8px; height: 8px; border-radius: 50%; background: var(--ambre); flex: none; } }
</style>
