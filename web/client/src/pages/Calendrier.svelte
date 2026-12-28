<script>
  import Feuille from '../composants/Feuille.svelte';
  import Graphe from '../composants/Graphe.svelte';
  import Pli from '../composants/Pli.svelte';
  import RangPari from '../composants/RangPari.svelte';
  import Retour from '../composants/Retour.svelte';
  import { paris as lireParis } from '../lib/api.js';
  import { lire, regrouper } from '../lib/calculs.js';
  import { argent, etat, filtrer } from '../lib/etat.svelte.js';
  import { JOUR, JOURS, MOIS, MOIS_LONGS, date, jourDe, nombre, pluriel, ton } from '../lib/format.js';
  let avant = $state.raw(null), choisi = $state(null);
  const d = $derived(etat.retenus), jours = $derived(regrouper(d, 'Jour')), J = $derived(new Map(jours.map((g) => [g.debut, g]))), gagnants = $derived(jours.filter((g) => g.gain > 0).length);
  const mois = $derived.by(() => {
    const M = new Map();
    for (const g of jours) { const x = new Date(g.debut * JOUR), k = x.getUTCFullYear() * 12 + x.getUTCMonth(), m = M.get(k); if (m) m.gain += g.gain; else M.set(k, { k, gain: g.gain }); }
    return [...M.values()].sort((a, b) => a.k - b.k).map(({ k, gain }) => { const an = Math.floor(k / 12), m = k % 12, a = jourDe(Date.UTC(an, m, 1)), n = jourDe(Date.UTC(an, m + 1, 1)) - a; return { k, gain, nom: MOIS_LONGS[m] + (etat.saison === 'Toutes' ? ` ${an}` : ''), dec: (new Date(a * JOUR).getUTCDay() + 6) % 7, jours: Array.from({ length: n }, (_, i) => a + i) }; });
  });
  const borne = $derived.by(() => { const v = jours.map((g) => Math.abs(g.gain)).sort((a, b) => a - b); return v[Math.floor(v.length * 0.95)] || 1; });
  const g = $derived(J.get(choisi)), fond = (g) => `color-mix(in oklab, ${g.gain < 0 ? 'var(--rouge)' : 'var(--vert)'} ${Math.round(22 + Math.min(1, Math.abs(g.gain) / borne) * 78)}%, var(--fond))`;
  const long = (j) => { const x = new Date(j * JOUR); return `${JOURS[(x.getUTCDay() + 6) % 7]} ${x.getUTCDate()} ${MOIS_LONGS[x.getUTCMonth()]}`; };
  // La saison d'avant, a la meme date : la seule comparaison qui dit si l'on est en avance.
  const precedente = $derived(etat.saison === 'Toutes' ? null : (etat.suivi.saisons[etat.suivi.saisons.indexOf(etat.saison) + 1] ?? null));
  $effect(() => { const s = precedente; avant = null; if (s) lireParis(s).then((r) => s === precedente && (avant = r)).catch(() => {}); });
  const sujet = $derived({ per: null, chemin: etat.f.chemin }), autre = $derived(avant ? filtrer(lire(avant, etat.unites), sujet) : []), celle = $derived(filtrer(etat.paris, sujet));
  const suivre = (l, an) => { let c = 0; const z = jourDe(Date.UTC(an, 0, 1)), m = new Map([[0, 0]]); for (const o of l) m.set(o.jour - z, (c += o.gain)); return [...m].filter(([x]) => x >= 0 && x < 366); };
  const A = $derived(suivre(celle, +etat.saison)), B = $derived(suivre(autre, +precedente)), a = (S, x) => S.filter((p) => p[0] <= x).at(-1)?.[1] ?? 0, ici = $derived(A.at(-1)?.[0] ?? 0), avance = $derived(a(A, ici) - a(B, ici));
</script>

<div class="page">
  <Retour titre="Calendrier" />
  {#if !jours.length}<p class="vide">Aucun pari ici.</p>
  {:else}
    <section><p class="phrase haut"><b>{gagnants}</b> jours gagnants sur {jours.length}. Touche un jour pour l’ouvrir.</p>
      <div class="an">{#each mois as m (m.k)}<div><h2><span>{m.nom}</span><span class={ton(m.gain)}>{argent(m.gain)}</span></h2><div class="mois">{#each m.jours as j, i (j)}{#if J.has(j)}<button type="button" style:grid-column={i ? undefined : m.dec + 1} style:background={fond(J.get(j))} onclick={() => (choisi = j)}><span class="cache">{date(j)} : {argent(J.get(j).gain)}, {pluriel(J.get(j).paris, 'pari')}</span></button>{:else}<i style:grid-column={i ? undefined : m.dec + 1}></i>{/if}{/each}</div></div>{/each}</div></section>
    {#if A.length > 1 && B.length > 1}<Pli titre="Contre la saison {precedente}" aide="{argent(Math.abs(avance), false)} {avance < 0 ? 'de retard' : 'd’avance'} à la même date">
      <Graphe nom="Gains cumulés des deux saisons" ecrireY={(v) => argent(v, false)} y0={Math.min(0, ...A.map((p) => p[1]), ...B.map((p) => p[1]))} series={[{ nom: precedente, points: B, couleur: '#7f8591', large: 1.5 }, { nom: etat.saison, points: A, couleur: '#3cc9a7' }]} reperesX={MOIS.map((m, i) => [i * 30.42, m])} lire={(x) => ({ x, texte: `${date(jourDe(Date.UTC(+etat.saison, 0, 1)) + Math.round(x))} : ${argent(a(A, x))} contre ${argent(a(B, x))}` })} />
      <p class="leg"><span style:--t="#3cc9a7">{etat.saison}</span><span style:--t="#7f8591">{precedente}</span></p></Pli>{/if}
  {/if}
</div>
{#if g}<Feuille nom={long(choisi)} haut={choisi} fermer={() => (choisi = null)}><h2 class="titre">{long(choisi)}</h2><p class="somme {ton(g.gain)}">{argent(g.gain)}</p><p class="phrase">{pluriel(g.paris, 'pari')}, {nombre(g.gagnes)} gagné{g.gagnes > 1 ? 's' : ''}, {argent(g.mise, false, 0)} misés</p><div class="liste">{#each g.liste as o (o.rang)}<RangPari {o} />{/each}</div></Feuille>{/if}

<style>
  .haut { margin-bottom: 26px; } .an { display: grid; grid-template-columns: repeat(auto-fill, minmax(226px, 1fr)); gap: 40px 44px; } .an h2 { display: flex; justify-content: space-between; font-size: 17px; font-weight: 500; margin-bottom: 12px; }
  .mois { display: grid; grid-template-columns: repeat(7, 1fr); gap: 5px; } .mois button, .mois i { aspect-ratio: 1; border-radius: 32%; position: relative; } .mois i { background: rgb(255 255 255 / 0.03); } .mois button { transition: scale 0.3s var(--souple); } .mois button:hover { scale: 1.16; }
  .titre { font-size: 21px; padding-right: 48px; } .somme { font-size: 54px; font-weight: 500; letter-spacing: -0.05em; line-height: 1.2; } .liste { margin-top: 20px; } .leg { display: flex; gap: 20px; color: var(--e2); margin-top: 8px; } .leg span::before { content: ''; display: inline-block; width: 18px; border-top: 2px solid var(--t); vertical-align: 5px; margin-right: 8px; }
  @media (max-width: 900px) { .an { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 30px 26px; } .mois { gap: 4px; } .an h2 { font-size: 16px; } }
</style>
