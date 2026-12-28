<script>
  import Graphe from '../composants/Graphe.svelte';
  import Pli from '../composants/Pli.svelte';
  import Projection from '../composants/Projection.svelte';
  import Tete from '../composants/Tete.svelte';
  import { creux, suites } from '../lib/calculs.js';
  import { argent, etat } from '../lib/etat.svelte.js';
  import { MOIS, date, finir, jourDe, nombre, pluriel } from '../lib/format.js';
  const d = $derived(etat.retenus), c = $derived(creux(d)), S = $derived(suites(d)), J = (t) => date(jourDe(t));
  const longue = (g) => S.filter((s) => s.gagnee === g).reduce((a, s) => (!a || s.longueur > a.longueur ? s : a), null), perdue = $derived(longue(false)), gagnee = $derived(longue(true)), la = $derived(S.at(-1));
  const longueurs = $derived.by(() => { const m = Math.max(...S.map((s) => s.longueur), 1); return Array.from({ length: m }, (_, i) => ({ n: i + 1, g: S.filter((s) => s.gagnee && s.longueur === i + 1).length, p: S.filter((s) => !s.gagnee && s.longueur === i + 1).length })); }), plus = $derived(Math.max(...longueurs.flatMap((l) => [l.g, l.p]), 1));
  /** Cent vingt tranches, le pire de chacune : la forme sans le tremblement, et le fond reste le vrai. */
  const forme = $derived.by(() => { if (!d.length) return []; const a = d[0].jour, e = Math.max(1, d.at(-1).jour - a) / 119, v = new Map(); d.forEach((o, i) => { const k = Math.floor((o.jour - a) / e + 1e-9); v.set(k, Math.min(v.get(k) ?? 0, c.serie[i])); }); return [...v].map(([k, b]) => [a + k * e, b]); });
  const mois = $derived.by(() => { if (!d.length) return []; const a = new Date(d[0].t).getUTCFullYear(), n = new Date(d.at(-1).t).getUTCFullYear() - a + 1; return Array.from({ length: 12 * n }, (_, i) => [jourDe(Date.UTC(a, i, 1)), n > 1 && i % 12 === 0 ? String(a + i / 12) : MOIS[i % 12]]); });
</script>

<div class="page">
  <Tete titre="Bankroll et risque" />
  {#if !d.length}<p class="vide">Aucun pari ici.</p>
  {:else}
    <section><p class="geant">{argent(c.pire)}</p><p class="phrase dessous">{#if c.fond}La pire baisse, du {J(c.debut)} au {J(c.fond)}, {finir(c.retour ? `effacée le ${J(c.retour)}` : 'pas encore effacée')} {c.actuel < 0 ? `En ce moment, ${argent(c.actuel)} sous le sommet.` : 'En ce moment, au plus haut.'}{:else}Aucune baisse : chaque pari a gagné.{/if}</p></section>
    <section><Graphe nom="Baisse depuis le dernier sommet" ecrireY={(v) => argent(v, false, 0)} y1={0} series={[{ nom: 'Baisse', points: forme, couleur: '#f0605f', large: 2, aire: true }]} reperesX={mois} lire={(x) => { let i = d.findIndex((o) => o.jour >= x); if (i < 0) i = d.length - 1; return { x: d[i].jour, texte: `${date(d[i].jour)} : ${argent(c.serie[i])}` }; }} /></section>
    <div>
      <Pli titre="Les séries" aide="En ce moment : {pluriel(la.longueur, la.gagnee ? 'gagné' : 'perdu')} de suite"><p class="phrase bas">La plus longue suite perdue : <b>{perdue?.longueur ?? 0}</b>{perdue ? `, du ${J(perdue.debut)} au ${J(perdue.fin)}` : ''}. La plus longue gagnée : <b>{gagnee?.longueur ?? 0}</b>.</p>
        <ul>{#each longueurs as l (l.n)}<li><span>{l.n}</span><span class="b"><i style:width="{(l.g / plus) * 100}%"></i>{l.g || ''}</span><span class="b"><i class="p" style:width="{(l.p / plus) * 100}%"></i>{l.p || ''}</span></li>{/each}</ul></Pli>
      <Pli titre="Et la suite ?" aide="Six cents saisons possibles, à partir de tes paris"><Projection paris={d} /></Pli>
    </div>
  {/if}
</div>

<style> .dessous { margin-top: 12px; } .bas { margin-bottom: 16px; } li { display: grid; grid-template-columns: 22px 1fr 1fr; gap: 16px; align-items: center; height: 32px; color: var(--e2); } .b { display: flex; align-items: center; gap: 9px; font-size: 15px; } li i { height: 10px; border-radius: 9px; background: var(--vert); } li i.p { background: var(--rouge); } </style>
