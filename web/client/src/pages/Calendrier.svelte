<script>
  // Un carre par jour ; celui qu'on touche s'ouvre a cote.
  import Carte from '../composants/Carte.svelte';
  import Feuille from '../composants/Feuille.svelte';
  import Graphe from '../composants/Graphe.svelte';
  import RangPari from '../composants/RangPari.svelte';
  import Tete from '../composants/Tete.svelte';
  import { paris as lireParis } from '../lib/api.js';
  import { lire, regrouper } from '../lib/calculs.js';
  import { large } from '../lib/ecran.svelte.js';
  import { argent, etat, filtrer } from '../lib/etat.svelte.js';
  import { JOUR, JOURS, MOIS, MOIS_LONGS, date, jourDe, nombre, pluriel, ton } from '../lib/format.js';
  let avant = $state.raw(null), voulu = $state(null);
  const d = $derived(etat.retenus), jours = $derived(regrouper(d, 'Jour')), J = $derived(new Map(jours.map((g) => [g.debut, g]))), gagnants = $derived(jours.filter((g) => g.gain > 0).length), tri = $derived([...jours].sort((a, b) => a.gain - b.gain)), pire = $derived(tri[0]), haut = $derived(tri.at(-1));
  const semaine = $derived(regrouper(d, 'Jour de la semaine')), fort = $derived(Math.max(...semaine.map((g) => Math.abs(g.gain)), 1e-9));
  const mois = $derived.by(() => {
    const M = new Map();
    for (const g of jours) { const x = new Date(g.debut * JOUR), k = x.getUTCFullYear() * 12 + x.getUTCMonth(), m = M.get(k); if (m) m.gain += g.gain; else M.set(k, { k, gain: g.gain }); }
    return [...M.values()].sort((a, b) => a.k - b.k).map(({ k, gain }) => { const an = Math.floor(k / 12), m = k % 12, a = jourDe(Date.UTC(an, m, 1)), n = jourDe(Date.UTC(an, m + 1, 1)) - a; return { k, gain, nom: MOIS_LONGS[m] + (etat.saison === 'Toutes' ? ` ${an}` : ''), dec: (new Date(a * JOUR).getUTCDay() + 6) % 7, jours: Array.from({ length: n }, (_, i) => a + i) }; });
  });
  const borne = $derived.by(() => { const v = jours.map((g) => Math.abs(g.gain)).sort((a, b) => a - b); return v[Math.floor(v.length * 0.95)] || 1; });
  const choisi = $derived(J.has(voulu) ? voulu : large.current ? jours[0]?.debut : null), g = $derived(J.get(choisi));
  const fond = (x) => `color-mix(in oklab, ${x.gain < 0 ? 'var(--rouge)' : 'var(--vert)'} ${Math.round(24 + Math.min(1, Math.abs(x.gain) / borne) * 76)}%, var(--carte))`;
  const long = (j) => { const x = new Date(j * JOUR); return `${JOURS[(x.getUTCDay() + 6) % 7]} ${x.getUTCDate()} ${MOIS_LONGS[x.getUTCMonth()]}`; };
  // La saison d'avant, a la meme date : la seule comparaison qui dit si l'on est en avance.
  const precedente = $derived(etat.saison === 'Toutes' ? null : (etat.suivi.saisons[etat.suivi.saisons.indexOf(etat.saison) + 1] ?? null));
  $effect(() => { const s = precedente; avant = null; if (s) lireParis(s).then((r) => s === precedente && (avant = r)).catch(() => {}); });
  const sujet = $derived({ per: null, filtres: etat.f.filtres }), autre = $derived(avant ? filtrer(lire(avant, etat.unites), sujet) : []), celle = $derived(filtrer(etat.paris, sujet));
  const suivre = (l, an) => { let c = 0; const z = jourDe(Date.UTC(an, 0, 1)), m = new Map([[0, 0]]); for (const o of l) m.set(o.jour - z, (c += o.gain)); return [...m].filter(([x]) => x >= 0 && x < 366); };
  const A = $derived(suivre(celle, +etat.saison)), B = $derived(suivre(autre, +precedente)), a = (S, x) => S.filter((p) => p[0] <= x).at(-1)?.[1] ?? 0, ici = $derived(A.at(-1)?.[0] ?? 0), avance = $derived(a(A, ici) - a(B, ici));
</script>

{#snippet journee()}<div class="corps"><h2>{long(choisi)}</h2><p class="res {g.gain < 0 ? 'mal' : 'bon'}"><span>{pluriel(g.paris, 'pari')}, {nombre(g.gagnes)} gagné{g.gagnes > 1 ? 's' : ''}</span><b class="somme">{argent(g.gain)}</b></p><p class="discret">{argent(g.mise, false, 0)} misés, {argent(g.attendu)} attendus</p><div class="paris">{#each g.liste as o (o.rang)}<RangPari {o} />{/each}</div></div>{/snippet}

<div class="tout">
  <Tete titre="Calendrier" />
  {#if !jours.length}<div class="ct vide2">Aucun pari avec ces filtres.</div>
  {:else}
  <div class="k4"><Carte teinte="vert" icone="calendrier" titre="Jours gagnants" valeur="{nombre((gagnants / jours.length) * 100)} %">{gagnants} sur {jours.length} jours joués</Carte><Carte teinte="bleu" icone="liste" titre="Rythme" valeur={nombre(d.length / jours.length, 1)}>paris par jour joué</Carte>
    <Carte teinte="vert" icone="gain" titre="Meilleur jour" valeur={haut.gain > 0 ? argent(haut.gain) : 'Aucun'}>{haut.gain > 0 ? `${date(haut.debut)}, ${pluriel(haut.paris, 'pari')}` : 'aucun jour gagnant'}</Carte><Carte teinte="rouge" icone="baisse" titre="Pire jour" valeur={pire.gain < 0 ? argent(pire.gain) : 'Aucun'}>{pire.gain < 0 ? `${date(pire.debut)}, ${pluriel(pire.paris, 'pari')}` : 'aucun jour perdant'}</Carte></div>
  <div class="avec"><div>
      <div class="ct"><header><h2>Un carré par jour</h2><p class="lg"><i class="r1"></i><i class="r2"></i>perdu<i class="v2"></i><i class="v1"></i>gagné</p></header>
        <div class="an">{#each mois as m (m.k)}<div><h3><span>{m.nom}</span><span class={ton(m.gain)}>{argent(m.gain)}</span></h3><div class="mois">{#each m.jours as j, i (j)}{#if J.has(j)}<button type="button" class={{ la: j === choisi }} style:grid-column={i ? undefined : m.dec + 1} style:background={fond(J.get(j))} aria-pressed={j === choisi} onclick={() => (voulu = j)}><span class="cache">{date(j)} : {argent(J.get(j).gain)}, {pluriel(J.get(j).paris, 'pari')}</span></button>{:else}<i style:grid-column={i ? undefined : m.dec + 1}></i>{/if}{/each}</div></div>{/each}</div></div>
      <div class="ct"><header><h2>Par jour de la semaine</h2></header><div class="dans sem tab">{#each semaine as x (x.nom)}<p><span>{x.nom}</span><i><em class={{ moins: x.gain < 0 }} style:width="{(Math.abs(x.gain) / fort) * 50}%"></em></i><b class={ton(x.gain)}>{argent(x.gain)}</b><small>{pluriel(x.paris, 'pari')}</small></p>{/each}</div></div>
      {#if A.length > 1 && B.length > 1}<div class="ct"><header><h2>Contre la saison {precedente}</h2><p class="discret">{argent(Math.abs(avance), false)} {avance < 0 ? 'de retard' : 'd’avance'} à la même date</p></header>
        <div class="gr"><Graphe nom="Gains cumulés des deux saisons" ecrireY={(v) => argent(v, false, 0)} y0={Math.min(0, ...A.map((p) => p[1]), ...B.map((p) => p[1]))} series={[{ nom: precedente, points: B, couleur: '#858c9b', large: 1.6 }, { nom: etat.saison, points: A, couleur: '#2ebd96', large: 2.2 }]} reperesX={MOIS.map((m, i) => [i * 30.42, m])} lire={(x) => ({ x, texte: `${date(jourDe(Date.UTC(+etat.saison, 0, 1)) + Math.round(x))} : ${argent(a(A, x))} contre ${argent(a(B, x))}` })} /><p class="leg"><span style:--t="#2ebd96">{etat.saison}</span><span style:--t="#858c9b">{precedente}</span></p></div></div>{/if}
    </div>{#if large.current && g}<aside class="ct panneau" aria-label="La journée choisie">{@render journee()}</aside>{/if}</div>
  {/if}
</div>
{#if !large.current && g}<Feuille nom={long(choisi)} haut={choisi} fermer={() => (voulu = null)} serre>{@render journee()}</Feuille>{/if}

<style>
  .vide2 { padding: 18px; color: var(--e2); } .an { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 24px 34px; padding: 4px 18px 20px; } h3 { display: flex; justify-content: space-between; font-size: 15px; font-weight: 700; margin-bottom: 9px; } .mois { display: grid; grid-template-columns: repeat(7, 1fr); gap: 4px; } .mois button, .mois i { aspect-ratio: 1; border-radius: 6px; position: relative; } .mois i { background: rgb(255 255 255 / 0.03); } .mois button { transition: filter 0.2s; } .mois button:hover { filter: brightness(1.3); } .mois .la { box-shadow: 0 0 0 2px var(--carte), 0 0 0 4px var(--encre); z-index: 1; }
  .lg { display: flex; align-items: center; gap: 5px; color: var(--e2); font-size: 13.500px; } .lg i { width: 12px; height: 12px; border-radius: 4px; background: var(--rouge); } .lg .r2 { opacity: 0.45; } .lg .v2 { background: var(--vert); opacity: 0.45; margin-left: 12px; } .lg .v1 { background: var(--vert); }
  .sem p { display: grid; grid-template-columns: 84px minmax(0, 1fr) 80px 78px; gap: 12px; align-items: center; height: 36px; } .sem i { height: 12px; display: grid; grid-template-columns: 1fr; position: relative; border-radius: 4px; background: linear-gradient(90deg, transparent calc(50% - 0.5px), #3a404d 0 calc(50% + 0.5px), transparent 0); } .sem em { position: absolute; left: 50%; height: 100%; border-radius: 0 4px 4px 0; background: var(--vert); transition: width 0.6s var(--souple); } .sem .moins { left: auto; right: 50%; border-radius: 4px 0 0 4px; background: var(--rouge); } .sem b, .sem small { text-align: right; }
  .gr { padding: 0 14px 14px 8px; } .leg { display: flex; gap: 20px; color: var(--e2); padding: 8px 10px 0; } .leg span::before { content: ''; display: inline-block; width: 16px; border-top: 2px solid var(--t); vertical-align: 5px; margin-right: 8px; }
  .corps { display: grid; gap: 10px; padding: 16px 18px; } .res { display: flex; align-items: center; justify-content: space-between; border-radius: 12px; padding: 10px 14px; font-weight: 600; } .res b { font-size: 23px; font-weight: 800; } .bon { background: rgb(46 189 150 / 0.14); } .bon b { color: var(--vert); } .mal { background: rgb(240 96 95 / 0.13); } .mal b { color: var(--rouge); } .paris :global(.rang) { min-height: 54px; }
  @media (max-width: 900px) { .an { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 20px 22px; padding: 4px 14px 16px; } .sem p { grid-template-columns: 74px minmax(0, 1fr) 70px; } .sem small { display: none; } }
</style>
