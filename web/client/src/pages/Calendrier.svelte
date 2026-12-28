<script>
  import Chiffre from '../composants/Chiffre.svelte';
  import Choix from '../composants/Choix.svelte';
  import Graphe from '../composants/Graphe.svelte';
  import { paris as lireParis } from '../lib/api.js';
  import { lire, regrouper, synthese } from '../lib/calculs.js';
  import { argent, etat, filtrer } from '../lib/etat.svelte.js';
  import { JOUR, MOIS, date, jourDe, nombre, pluriel, ton } from '../lib/format.js';
  let mesure = $state('gain'), avant = $state.raw(null);
  const d = $derived(etat.retenus), jours = $derived(regrouper(d, 'Jour')), parJour = $derived(new Map(jours.map((g) => [g.debut, g])));
  const annees = $derived([...new Set(d.map((o) => new Date(o.t).getUTCFullYear()))].sort((a, b) => b - a));
  const gagnants = $derived(jours.filter((g) => g.gain > 0).length), meilleur = $derived(jours.reduce((a, g) => (!a || g.gain > a.gain ? g : a), null)), pire = $derived(jours.reduce((a, g) => (!a || g.gain < a.gain ? g : a), null));
  const VAL = { gain: (g) => g.gain, paris: (g) => g.paris, attendu: (g) => g.attendu }, borne = $derived.by(() => { const v = jours.map((g) => Math.abs(VAL[mesure](g))).sort((a, b) => a - b); return v[Math.floor(v.length * 0.95)] || 1; });
  function fond(g) { const v = VAL[mesure](g), p = Math.round(20 + Math.min(1, Math.abs(v) / borne) * 80); return `color-mix(in srgb, ${mesure === 'gain' ? (v < 0 ? '#e5534f' : '#2fbf9f') : mesure === 'paris' ? '#2fbf9f' : '#4f8ff0'} ${p}%, #15171c)`; }
  function grille(an) {
    const a = jourDe(Date.UTC(an, 0, 1)), n = jourDe(Date.UTC(an + 1, 0, 1)) - a, dec = (new Date(a * JOUR).getUTCDay() + 6) % 7;
    return { cases: Array.from({ length: n }, (_, i) => ({ j: a + i, col: Math.floor((i + dec) / 7) + 1, ligne: ((i + dec) % 7) + 1 })), mois: MOIS.map((m, i) => ({ m, col: Math.floor((jourDe(Date.UTC(an, i, 1)) - a + dec) / 7) + 1 })) };
  }
  // La saison d'avant, a la meme date : la seule comparaison qui dit si l'on est en avance.
  const precedente = $derived(etat.suivi.saisons[etat.suivi.saisons.indexOf(etat.saison) + 1] ?? null);
  $effect(() => { const s = precedente; avant = null; if (s) lireParis(s).then((r) => s === precedente && (avant = r)).catch(() => {}); });
  const autre = $derived(avant ? filtrer(lire(avant, etat.unites), { ...etat.f, per: null }) : []), celle = $derived(filtrer(etat.paris, { ...etat.f, per: null }));
  const suivre = (l, an) => { let c = 0; const z = jourDe(Date.UTC(an, 0, 1)), m = new Map([[0, 0]]); for (const o of l) m.set(o.jour - z, (c += o.gain)); return [...m].filter(([x]) => x >= 0 && x < 366); };
  const A = $derived(suivre(celle, +etat.saison)), B = $derived(suivre(autre, +precedente)), ici = $derived(A.at(-1)?.[0] ?? 0), alors = $derived(B.filter(([x]) => x <= ici).at(-1));
  const a = (S, x) => S.filter((p) => p[0] <= x).at(-1)?.[1] ?? 0;
</script>

<div class="page">
  <h1>Calendrier</h1>
  {#if !jours.length}<p class="vide">Aucun pari avec ces filtres.</p>
  {:else}
  <div class="quatre">
    <Chiffre icone="calendrier" titre="Jours gagnants" valeur="{nombre((gagnants / jours.length) * 100)} %">{gagnants} sur {jours.length} jours joués</Chiffre>
    <Chiffre teinte="bleu" icone="doc" titre="Rythme" valeur={nombre(d.length / jours.length, 1)}>paris par jour joué</Chiffre>
    <Chiffre icone="gain" titre="Meilleur jour" valeur={argent(meilleur.gain)}>{date(meilleur.debut)}, {pluriel(meilleur.paris, 'pari')}</Chiffre>
    <Chiffre teinte="rouge" icone="baisse" titre="Pire jour" valeur={argent(pire.gain)}>{date(pire.debut)}, {pluriel(pire.paris, 'pari')}</Chiffre>
  </div>
  <section><div class="entete"><h2>Un carré par jour</h2><Choix nom="Mesure" options={[['gain', 'Gains'], ['attendu', 'Attendu'], ['paris', 'Paris']]} bind:valeur={mesure} /></div>
    {#each annees as an (an)}{#if annees.length > 1}<h3>{an}</h3>{/if}<div class="defile"><div class="cal">
      {#each grille(an).mois as m (m.m)}<span style:grid-column={m.col}>{m.m}</span>{/each}
      {#each grille(an).cases as c (c.j)}{#if parJour.has(c.j)}<button type="button" style:grid-area="{c.ligne + 1} / {c.col}" style:background={fond(parJour.get(c.j))} aria-pressed={etat.f.per?.[0] === c.j && etat.f.per?.[1] === c.j} title="{date(c.j)} : {argent(parJour.get(c.j).gain)}, {pluriel(parJour.get(c.j).paris, 'pari')}" onclick={() => etat.filtrerSur('Jour', parJour.get(c.j))}><span class="cache">{date(c.j)} : {argent(parJour.get(c.j).gain)}</span></button>{:else}<i style:grid-area="{c.ligne + 1} / {c.col}"></i>{/if}{/each}
    </div></div>{/each}
    <p class="phrase">Touche un jour pour ne garder que lui, touche-le encore pour tout revoir.</p></section>
  {#if A.length > 1 && B.length > 1}<section><h2>Contre la saison {precedente}</h2>
    <p class="phrase espace">À la même date, la saison {precedente} en était à <b class={ton(alors?.[1])}>{argent(alors?.[1] ?? 0)}</b> ; celle-ci en est à <b class={ton(A.at(-1)[1])}>{argent(A.at(-1)[1])}</b>, soit <b>{argent(A.at(-1)[1] - (alors?.[1] ?? 0))}</b>.</p>
    <Graphe nom="Gains cumulés des deux saisons" ecrireY={(v) => argent(v, false)} y0={Math.min(0, ...A.map((p) => p[1]), ...B.map((p) => p[1]))} series={[{ nom: precedente, points: B, couleur: '#7c8494', large: 1.5 }, { nom: etat.saison, points: A, couleur: '#32b296' }]} reperesX={MOIS.map((m, i) => [i * 30.42, m])} lire={(x) => ({ x, texte: `${date(jourDe(Date.UTC(+etat.saison, 0, 1)) + Math.round(x))} : ${argent(a(A, x))} contre ${argent(a(B, x))}` })} />
    <p class="leg"><span style:--t="#32b296">{etat.saison}</span><span style:--t="#7c8494">{precedente}</span></p></section>{/if}
  {/if}
</div>

<style>
  .defile { overflow-x: auto; padding-bottom: 6px; contain: inline-size; } .cal { display: grid; grid-template-columns: repeat(54, minmax(13px, 1fr)); grid-template-rows: 22px repeat(7, auto); gap: 3px; min-width: 860px; } .cal > span { grid-row: 1; color: var(--e2); font-size: 14px; white-space: nowrap; } .cal button, .cal i { position: relative; aspect-ratio: 1; border-radius: 3px; background: rgb(255 255 255 / 0.035); } .cal button:hover { outline: 2px solid #fff; } .cal button[aria-pressed='true'] { outline: 2px solid var(--vert); }
  h3 { margin: 14px 0 4px; } .phrase { margin-top: 10px; } .espace { margin: 8px 0 14px; } .leg { display: flex; gap: 20px; color: var(--e2); margin-top: 8px; } .leg span::before { content: ''; display: inline-block; width: 18px; border-top: 2px solid var(--t); vertical-align: 5px; margin-right: 8px; }
</style>
