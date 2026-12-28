<script>
  import Chiffre from '../composants/Chiffre.svelte';
  import Choix from '../composants/Choix.svelte';
  import Graphe from '../composants/Graphe.svelte';
  import { creux, projection, suites } from '../lib/calculs.js';
  import { argent, etat } from '../lib/etat.svelte.js';
  import { MOIS, date, jourDe, nombre, pluriel } from '../lib/format.js';
  let mode = $state('fixe'), part = $state(0.4), kelly = $state(0.25), plafond = $state(1), horizon = $state(500), perteMax = $state(50), p = $state.raw(null);
  const d = $derived(etat.retenus), c = $derived(creux(d)), S = $derived(suites(d)), J = (t) => date(jourDe(t));
  const longue = (g) => S.filter((s) => s.gagnee === g).reduce((a, s) => (!a || s.longueur > a.longueur ? s : a), null), perdue = $derived(longue(false)), gagnee = $derived(longue(true)), la = $derived(S.at(-1));
  const longueurs = $derived.by(() => { const m = Math.max(...S.map((s) => s.longueur), 1); return Array.from({ length: m }, (_, i) => ({ n: i + 1, g: S.filter((s) => s.gagnee && s.longueur === i + 1).length, p: S.filter((s) => !s.gagnee && s.longueur === i + 1).length })); }), plus = $derived(Math.max(...longueurs.flatMap((l) => [l.g, l.p]), 1));
  // Sans euros, tout part de 100 : on montre une forme, pas une somme.
  const capital = $derived(etat.unites ? 100 : etat.suivi.bankroll || 1000), ecrire = (v) => (etat.unites ? nombre(v) : argent(v, false, 0));
  $effect(() => { const l = d, o = { capital, part, kelly: mode === 'kelly' ? kelly : 0, plafond, horizon, perteMax }, m = setTimeout(() => (p = projection(l, o)), 120); return () => clearTimeout(m); });
  const mois = $derived(d.length ? MOIS.map((m, i) => [jourDe(Date.UTC(new Date(d.at(-1).t).getUTCFullYear(), i, 1)), m]) : []);
</script>

<div class="page">
  <h1>Risque</h1>
  {#if !d.length}<p class="vide">Aucun pari avec ces filtres.</p>
  {:else}
  <div class="quatre">
    <Chiffre teinte="rouge" icone="baisse" titre="Pire baisse" valeur={argent(c.pire)}>{c.fond ? `${J(c.debut)} au ${J(c.fond)}, ${c.retour ? `effacée le ${J(c.retour)}` : 'pas encore effacée'}` : 'aucune'}</Chiffre>
    <Chiffre teinte={c.actuel < 0 ? 'ambre' : 'vert'} icone="gain" titre="Depuis le sommet" valeur={c.actuel < 0 ? argent(c.actuel) : 'au plus haut'}>{!etat.unites && etat.suivi.bankroll && c.actuel < 0 ? `${nombre((-c.actuel / etat.suivi.bankroll) * 100, 1)} % de la bankroll` : c.actuel < 0 ? 'sous le dernier sommet' : 'aucune baisse en cours'}</Chiffre>
    <Chiffre teinte="rouge" icone="liste" titre="Plus longue suite perdue" valeur={nombre(perdue?.longueur ?? 0)}>{perdue ? `du ${J(perdue.debut)} au ${J(perdue.fin)}` : ''}</Chiffre>
    <Chiffre icone="liste" titre="Plus longue suite gagnée" valeur={nombre(gagnee?.longueur ?? 0)}>en ce moment : {pluriel(la.longueur, la.gagnee ? 'gagné' : 'perdu')}</Chiffre>
  </div>
  <section class="deux large"><div><h2>Distance au dernier sommet</h2>
      <Graphe nom="Baisse depuis le dernier sommet" ecrireY={(v) => argent(v, false, 0)} y1={0} series={[{ nom: 'Baisse', points: d.map((o, i) => [o.jour + (o.t % 864e5) / 864e5, c.serie[i]]), couleur: '#f0605f', large: 1.4, aire: true }]} reperesX={mois} lire={(x) => { let i = d.findIndex((o) => o.jour >= x); if (i < 0) i = d.length - 1; return { x: d[i].jour, texte: `${date(d[i].jour)} : ${argent(c.serie[i])}` }; }} /></div>
    <div><h2>Longueur des suites</h2><ul>{#each longueurs as l (l.n)}<li><span>{l.n}</span><i style:width="{(l.g / plus) * 100}%"></i><b>{l.g || ''}</b><i class="p" style:width="{(l.p / plus) * 100}%"></i><b>{l.p || ''}</b></li>{/each}</ul><p class="discret">En vert les suites gagnées, en rouge les perdues : combien de chaque longueur.</p></div></section>
  <section><h2>Et la suite ?</h2><p class="phrase">On rejoue au hasard les paris affichés pour dessiner six cents saisons possibles. C'est l'avenir tel que le passé : si l'avantage disparaît, cette projection ne le sait pas.</p>
    <div class="reglages"><Choix nom="Mise" options={[['fixe', '% fixe'], ['kelly', 'Kelly']]} bind:valeur={mode} />
      {#if mode === 'fixe'}<label>Par pari <input type="range" min="0.1" max="5" step="0.1" bind:value={part} /><b>{nombre(part, 1)} %</b></label>{:else}<label>Fraction <input type="range" min="0.05" max="1" step="0.05" bind:value={kelly} /><b>{nombre(kelly, 2)}</b></label><label>Plafond <input type="range" min="0.2" max="10" step="0.2" bind:value={plafond} /><b>{nombre(plafond, 1)} %</b></label>{/if}
      <label>Paris à venir <input type="range" min="100" max="2000" step="100" bind:value={horizon} /><b>{nombre(horizon)}</b></label><label>Perte qui arrête tout <input type="range" min="10" max="90" step="5" bind:value={perteMax} /><b>{perteMax} %</b></label></div>
    {#if p}<dl><div><dt>Au milieu</dt><dd>{ecrire(p.colonnes.at(-1).milieu)}</dd></div><div><dt>Neuf fois sur dix, entre</dt><dd>{ecrire(p.colonnes.at(-1).bas)} et {ecrire(p.colonnes.at(-1).haut)}</dd></div><div><dt>Finir en perte</dt><dd class={p.enPerte > 25 ? 'r' : ''}>{nombre(p.enPerte)} % des cas</dd></div><div><dt>Baisse à encaisser</dt><dd>{nombre(p.baisse)} %, une fois sur deux</dd></div><div><dt>Atteindre la perte limite</dt><dd class={p.arret > 5 ? 'r' : ''}>{nombre(p.arret, p.arret < 1 ? 1 : 0)} % des cas</dd></div></dl>
      <Graphe nom="Saisons possibles" hauteur={300} ecrireY={ecrire} zone={p.colonnes.map((x) => [x.k, x.bas, x.haut])} series={[{ nom: 'milieu', points: p.colonnes.map((x) => [x.k, x.milieu]), couleur: '#32b296' }, { nom: 'depart', points: [[0, capital], [horizon, capital]], couleur: '#a6acb8', tirets: '5 6', large: 1 }]} reperesX={[0.25, 0.5, 0.75, 1].map((f) => [Math.round(horizon * f), nombre(Math.round(horizon * f))])} lire={(k) => { const x = p.colonnes.reduce((m, q) => (Math.abs(q.k - k) < Math.abs(m.k - k) ? q : m)); return { x: x.k, texte: `Après ${nombre(x.k)} paris : ${ecrire(x.bas)} à ${ecrire(x.haut)}` }; }} />
    {:else}<p class="vide">Il faut au moins 30 paris pour projeter.</p>{/if}</section>
  {/if}
</div>

<style>
  .large { grid-template-columns: minmax(0, 1.8fr) minmax(0, 1fr); gap: 34px; } h2 { margin-bottom: 10px; } li { display: grid; grid-template-columns: 22px 1fr 26px 1fr 26px; gap: 8px; align-items: center; height: 26px; } li span { color: var(--e2); text-align: right; } li i { height: 9px; border-radius: 3px; background: var(--vert); } li i.p { background: var(--rouge); } li b { font-weight: 400; color: var(--e2); font-size: 15px; } .large .discret { margin-top: 8px; }
  .reglages { display: flex; flex-wrap: wrap; gap: 8px 30px; margin: 14px 0; } label { display: flex; align-items: center; gap: 10px; color: var(--e2); } label input { width: 120px; } label b { color: var(--encre); min-width: 46px; } dl { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 10px 24px; margin: 18px 0 14px; } dt { color: var(--e2); } dd { font-size: 19px; font-weight: 600; }
  @media (max-width: 900px) { .large { grid-template-columns: minmax(0, 1fr); } .reglages { gap: 4px 20px; } label { width: 100%; min-height: 44px; } label input { flex: 1; } dl { grid-template-columns: 1fr 1fr; } }
</style>
