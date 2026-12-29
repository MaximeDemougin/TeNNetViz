<script>
  // Ce que la saison a coute au pire, ses series, et ce qui peut suivre.
  import Caisse from '../composants/Caisse.svelte';
  import Emo from '../composants/Emo.svelte';
  import Faits from '../composants/Faits.svelte';
  import Graphe from '../composants/Graphe.svelte';
  import Projection from '../composants/Projection.svelte';
  import Tete from '../composants/Tete.svelte';
  import { survol } from '../lib/bulle.svelte.js';
  import { creux, glissant, suites } from '../lib/calculs.js';
  import { argent, etat } from '../lib/etat.svelte.js';
  import { MOIS, date, jourDe, nombre, pluriel, pourcent } from '../lib/format.js';
  let fenetre = $state(50);
  const d = $derived(etat.retenus), c = $derived(creux(d)), S = $derived(suites(d)), J = (t) => date(jourDe(t));
  const longue = (g) => S.filter((s) => s.gagnee === g).reduce((a, s) => (!a || s.longueur > a.longueur ? s : a), null), perdue = $derived(longue(false)), gagnee = $derived(longue(true));
  const longueurs = $derived.by(() => { const m = Math.max(...S.map((s) => s.longueur), 1); return Array.from({ length: m }, (_, i) => ({ n: i + 1, g: S.filter((s) => s.gagnee && s.longueur === i + 1).length, p: S.filter((s) => !s.gagnee && s.longueur === i + 1).length })).filter((l) => l.g || l.p); }), plus = $derived(Math.max(...longueurs.flatMap((l) => [l.g, l.p]), 1));
  /** Cent soixante tranches, le pire de chacune : la forme sans le tremblement, et le fond reste le vrai. */
  const forme = $derived.by(() => { if (!d.length) return []; const a = d[0].jour, e = Math.max(1, d.at(-1).jour - a) / 159, v = new Map(); d.forEach((o, i) => { const k = Math.floor((o.jour - a) / e + 1e-9); v.set(k, Math.min(v.get(k) ?? 0, c.serie[i])); }); return [...v].map(([k, b]) => [a + k * e, b]); });
  const mois = $derived.by(() => { if (!d.length) return []; const a = new Date(d[0].t).getUTCFullYear(), n = new Date(d.at(-1).t).getUTCFullYear() - a + 1; return Array.from({ length: 12 * n }, (_, i) => [jourDe(Date.UTC(a, i, 1)), n > 1 && i % 12 === 0 ? String(a + i / 12) : MOIS[i % 12]]); });
  const roule = $derived(glissant(d, fenetre)), parMois = $derived.by(() => { const out = []; let avant = null; d.forEach((o, i) => { const m = new Date(o.t).getUTCMonth(); if (m !== avant) { avant = m; if (i >= fenetre - 1) out.push([i, MOIS[m]]); } }); return out; });
</script>

<div class="tout">
  <Tete titre="Bankroll et risque" />
  {#if !d.length}<div class="ct vide2">Aucun pari avec ces filtres.</div>
  {:else}
  <Faits faits={[{ nom: 'Pire baisse', v: c.fond ? argent(c.pire) : 'aucune', ton: c.fond ? 'r' : '', dit: c.fond ? { titre: `Du ${J(c.debut)} au ${J(c.fond)}` } : null }, c.actuel < 0 && { nom: 'Sommet', v: argent(c.actuel), ton: 'r', dit: !etat.unites && etat.suivi.bankroll ? { titre: 'Sous le dernier sommet', sous: `${nombre((-c.actuel / etat.suivi.bankroll) * 100, 1)} % de la bankroll` } : null }, perdue && { nom: 'Pire série', v: pluriel(perdue.longueur, 'perdu'), dit: { titre: `Jusqu’au ${J(perdue.fin)}`, lignes: gagnee ? [['Meilleure', pluriel(gagnee.longueur, 'gagné')]] : [] } }]} />
  <div class="ct"><header><h2><Emo de="Distance au dernier sommet" />Distance au dernier sommet</h2>{#if c.fond}<p class="discret">{c.retour ? `pire baisse effacée le ${J(c.retour)}` : 'pire baisse pas encore effacée'}</p>{/if}</header><div class="gr"><Graphe nom="Baisse depuis le dernier sommet" hauteur={240} ecrireY={(v) => argent(v, false, 0)} y1={0} series={[{ nom: 'Baisse', points: forme, couleur: 'var(--rouge)', large: 2, aire: true }]} reperesX={mois} lire={(x) => { let i = d.findIndex((o) => o.jour >= x); if (i < 0) i = d.length - 1; return { x: d[i].jour, texte: `${date(d[i].jour)} : ${argent(c.serie[i])}` }; }} /></div></div>
  <div class="duo2">
    <div class="ct"><header><h2><Emo de="Longueur des séries" />Longueur des séries</h2><p class="lg"><i class="v1"></i>gagnées<i class="r1"></i>perdues</p></header><div class="dans tab">{#each longueurs as l (l.n)}<p class="se" {@attach survol(() => ({ titre: `${l.n} de suite`, lignes: [['Gagnés', `${l.g} fois`, 'v'], ['Perdus', `${l.p} fois`, 'r']] }), null, null, 'dessus')}><b>{l.n}</b><span><i style:width="{(l.g / plus) * 100}%"></i></span><span><i class="p1" style:width="{(l.p / plus) * 100}%"></i></span></p>{/each}</div></div>
    <div class="ct"><header><h2><Emo de="ROI des derniers paris" />ROI des derniers paris</h2>{#each [30, 50, 100] as n (n)}<button type="button" class="pp" aria-pressed={fenetre === n} onclick={() => (fenetre = n)}>{n}</button>{/each}</header><div class="gr">{#if roule.length > 1}<Graphe nom="ROI des derniers paris" hauteur={250} ecrireY={(v) => `${nombre(v)} %`} series={[{ nom: 'roi', points: roule, couleur: 'signe', large: 1.8 }]} reperesX={parMois} lire={(x) => { const k = Math.max(fenetre - 1, Math.min(d.length - 1, Math.round(x))); return { x: k, texte: `${date(d[k].jour)} : ${pourcent(roule[k - fenetre + 1][1])}` }; }} />{:else}<p class="vide">Il faut plus de {fenetre} paris.</p>{/if}</div>{#if roule.length > 1}<p class="note">Il bouge beaucoup, même quand tout va bien.</p>{/if}</div>
  </div>
  <Projection paris={d} />
  {/if}
  <Caisse />
</div>

<style>
  .vide2 { padding: 24px; color: var(--e2); } .gr { padding: 0 16px 20px 10px; } .vide { padding: 16px; } .note { color: var(--e2); padding: 0 var(--bord) 22px; } .lg { display: flex; align-items: center; gap: 8px; color: var(--e2); } .lg i { width: 12px; height: 12px; border-radius: 5px; } .v1 { background: var(--vert); } .r1 { background: var(--rouge); margin-left: 8px; }
  .se { display: grid; grid-template-columns: 24px 1fr 1fr; gap: 16px; align-items: center; height: 32px; margin: 0 -12px; padding: 0 12px; border-radius: 9px; transition: background 0.2s; } .se:hover { background: var(--survol); } .se b { text-align: right; font-weight: 400; color: var(--e2); } .se i { display: block; min-width: 0; height: 14px; border-radius: 5px; background: var(--vert); opacity: 0.7; transition: opacity 0.2s, width 0.6s var(--souple); } .se:hover i { opacity: 1; } .se .p1 { background: var(--rouge); }
  @media (max-width: 1100px) { .duo2 { grid-template-columns: minmax(0, 1fr); } }
</style>
