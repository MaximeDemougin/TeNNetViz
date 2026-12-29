<script>
  // Ce que la saison a coute au pire, et ce qui peut suivre.
  import Emo from '../composants/Emo.svelte';
  import Faits from '../composants/Faits.svelte';
  import Graphe from '../composants/Graphe.svelte';
  import Projection from '../composants/Projection.svelte';
  import Tete from '../composants/Tete.svelte';
  import { creux } from '../lib/calculs.js';
  import { argent, etat } from '../lib/etat.svelte.js';
  import { MOIS, date, jourDe, nombre } from '../lib/format.js';
  const d = $derived(etat.retenus), c = $derived(creux(d)), J = (t) => date(jourDe(t));
  /** Cent soixante tranches, le pire de chacune : la forme sans le tremblement, et le fond reste le vrai. */
  const forme = $derived.by(() => { if (!d.length) return []; const a = d[0].jour, e = Math.max(1, d.at(-1).jour - a) / 159, v = new Map(); d.forEach((o, i) => { const k = Math.floor((o.jour - a) / e + 1e-9); v.set(k, Math.min(v.get(k) ?? 0, c.serie[i])); }); return [...v].map(([k, b]) => [a + k * e, b]); });
  const mois = $derived.by(() => { if (!d.length) return []; const a = new Date(d[0].t).getUTCFullYear(), n = new Date(d.at(-1).t).getUTCFullYear() - a + 1; return Array.from({ length: 12 * n }, (_, i) => [jourDe(Date.UTC(a, i, 1)), n > 1 && i % 12 === 0 ? String(a + i / 12) : MOIS[i % 12]]); });
</script>

<div class="tout">
  <Tete titre="Risque" />
  {#if !d.length}<div class="ct vide2">Aucun pari avec ces filtres.</div>
  {:else}
  <Faits faits={[{ nom: 'Pire baisse', v: c.fond ? argent(c.pire) : 'aucune', ton: c.fond ? 'r' : '', dit: c.fond ? { titre: `Du ${J(c.debut)} au ${J(c.fond)}` } : null }, c.actuel < 0 && { nom: 'Sommet', v: argent(c.actuel), ton: 'r', dit: !etat.unites && etat.suivi.bankroll ? { titre: 'Sous le dernier sommet', sous: `${nombre((-c.actuel / etat.suivi.bankroll) * 100, 1)} % de la bankroll` } : null }]} />
  <div class="ct"><header><h2><Emo de="Distance au dernier sommet" />Distance au dernier sommet</h2>{#if c.fond}<p class="discret">{c.retour ? `pire baisse effacée le ${J(c.retour)}` : 'pire baisse pas encore effacée'}</p>{/if}</header><div class="gr"><Graphe nom="Baisse depuis le dernier sommet" hauteur={240} ecrireY={(v) => argent(v, false, 0)} y1={0} series={[{ nom: 'Baisse', points: forme, couleur: 'var(--rouge)', large: 2, aire: true }]} reperesX={mois} lire={(x) => { let i = d.findIndex((o) => o.jour >= x); if (i < 0) i = d.length - 1; return { x: d[i].jour, texte: `${date(d[i].jour)} : ${argent(c.serie[i])}` }; }} /></div></div>
  <Projection paris={d} />
  {/if}
</div>

<style>
  .vide2 { padding: 24px; color: var(--e2); } .gr { padding: 0 16px 20px 10px; }
</style>
