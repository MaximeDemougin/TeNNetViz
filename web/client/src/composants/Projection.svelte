<script>
  // Rejouer au hasard les paris passes. Ne se calcule que si on l'ouvre.
  import Graphe from './Graphe.svelte';
  import Segments from './Segments.svelte';
  import { projection } from '../lib/calculs.js';
  import { argent, etat } from '../lib/etat.svelte.js';
  import { nombre } from '../lib/format.js';
  let { paris } = $props();
  let mode = $state('fixe'), part = $state(0.4), kelly = $state(0.25), plafond = $state(1), horizon = $state(500), perteMax = $state(50), p = $state.raw(null);
  // Sans euros, tout part de 100 : on montre une forme, pas une somme.
  const capital = $derived(etat.unites ? 100 : etat.suivi.bankroll || 1000), ecrire = (v) => (etat.unites ? nombre(v) : argent(v, false, 0));
  $effect(() => { const l = paris, o = { capital, part, kelly: mode === 'kelly' ? kelly : 0, plafond, horizon, perteMax }, m = setTimeout(() => (p = projection(l, o)), 120); return () => clearTimeout(m); });
</script>

{#if p}<p class="phrase">Après {nombre(horizon)} paris, <b>{ecrire(p.colonnes.at(-1).milieu)}</b> au milieu, et neuf fois sur dix entre <b>{ecrire(p.colonnes.at(-1).bas)}</b> et <b>{ecrire(p.colonnes.at(-1).haut)}</b>.</p>
  <div class="gr"><Graphe nom="Saisons possibles" hauteur={280} ecrireY={ecrire} zone={p.colonnes.map((x) => [x.k, x.bas, x.haut])} series={[{ nom: 'milieu', points: p.colonnes.map((x) => [x.k, x.milieu]), couleur: '#2ebd96' }, { nom: 'depart', points: [[0, capital], [horizon, capital]], couleur: '#a3a9b6', tirets: '5 6', large: 1 }]} reperesX={[0.25, 0.5, 0.75, 1].map((f) => [Math.round(horizon * f), nombre(Math.round(horizon * f))])} lire={(k) => { const x = p.colonnes.reduce((m, q) => (Math.abs(q.k - k) < Math.abs(m.k - k) ? q : m)); return { x: x.k, texte: `Après ${nombre(x.k)} paris : ${ecrire(x.bas)} à ${ecrire(x.haut)}` }; }} /></div>
  <dl class="faits"><div><dt>Finir en perte</dt><dd class={p.enPerte > 25 ? 'r' : ''}>{nombre(p.enPerte)} %</dd></div><div><dt>Baisse à encaisser</dt><dd>{nombre(p.baisse)} %</dd></div><div><dt>Perdre {perteMax} %</dt><dd class={p.arret > 5 ? 'r' : ''}>{nombre(p.arret, p.arret < 1 ? 1 : 0)} %</dd></div></dl>
{:else}<p class="vide">Il faut au moins 30 paris pour projeter.</p>{/if}
<div class="reglages"><Segments nom="Mise" options={[['fixe', 'Mise fixe'], ['kelly', 'Kelly']]} valeur={mode} changer={(v) => (mode = v)} />
  {#if mode === 'fixe'}<label><span>Par pari</span><input type="range" min="0.1" max="5" step="0.1" bind:value={part} /><b>{nombre(part, 1)} %</b></label>{:else}<label><span>Fraction</span><input type="range" min="0.05" max="1" step="0.05" bind:value={kelly} /><b>{nombre(kelly, 2)}</b></label><label><span>Plafond</span><input type="range" min="0.2" max="10" step="0.2" bind:value={plafond} /><b>{nombre(plafond, 1)} %</b></label>{/if}
  <label><span>Paris à venir</span><input type="range" min="100" max="2000" step="100" bind:value={horizon} /><b>{nombre(horizon)}</b></label><label><span>Perte qui arrête tout</span><input type="range" min="10" max="90" step="5" bind:value={perteMax} /><b>{perteMax} %</b></label></div>
<p class="phrase">C’est l’avenir tel que le passé : si l’avantage disparaît, cette projection ne le saura pas.</p>

<style> .gr { margin: 20px 0; } .reglages { display: grid; gap: 4px; margin: 26px 0 18px; justify-items: start; } label { display: grid; grid-template-columns: 180px minmax(0, 260px) 70px; gap: 16px; align-items: center; min-height: 44px; color: var(--e2); } label b { color: var(--encre); font-weight: 500; } input { width: 100%; } @media (max-width: 900px) { label { width: 100%; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr) 56px; gap: 10px; } } </style>
