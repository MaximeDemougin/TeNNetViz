<script>
  // Rejouer au hasard les paris passes, six cents fois.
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

<div class="ct"><header><h2>Et la suite ?</h2><Segments nom="Mise" options={[['fixe', 'Mise fixe'], ['kelly', 'Kelly']]} valeur={mode} changer={(v) => (mode = v)} /></header>
  <div class="cote"><div class="reg">
      {#if mode === 'fixe'}<label><span>Mise par pari<b>{nombre(part, 1)} %</b></span><input type="range" min="0.1" max="5" step="0.1" bind:value={part} /></label>{:else}<label><span>Fraction de Kelly<b>{nombre(kelly, 2)}</b></span><input type="range" min="0.05" max="1" step="0.05" bind:value={kelly} /></label><label><span>Plafond par pari<b>{nombre(plafond, 1)} %</b></span><input type="range" min="0.2" max="10" step="0.2" bind:value={plafond} /></label>{/if}
      <label><span>Paris à venir<b>{nombre(horizon)}</b></span><input type="range" min="100" max="2000" step="100" bind:value={horizon} /></label><label><span>Perte qui arrête tout<b>{perteMax} %</b></span><input type="range" min="10" max="90" step="5" bind:value={perteMax} /></label>
      {#if p}<dl class="tab"><div><dt>Au milieu</dt><dd>{ecrire(p.colonnes.at(-1).milieu)}</dd></div><div><dt>9 fois sur 10, entre</dt><dd>{ecrire(p.colonnes.at(-1).bas)} et {ecrire(p.colonnes.at(-1).haut)}</dd></div><div><dt>Finir en perte</dt><dd class={p.enPerte > 25 ? 'r' : ''}>{nombre(p.enPerte)} % des cas</dd></div><div><dt>Baisse à encaisser</dt><dd>{nombre(p.baisse)} %, une fois sur deux</dd></div><div><dt>Perdre {perteMax} %</dt><dd class={p.arret > 5 ? 'r' : ''}>{nombre(p.arret, p.arret < 1 ? 1 : 0)} % des cas</dd></div></dl>{/if}</div>
    <div>{#if p}<Graphe nom="Saisons possibles" hauteur={320} ecrireY={ecrire} zone={p.colonnes.map((x) => [x.k, x.bas, x.haut])} series={[{ nom: 'milieu', points: p.colonnes.map((x) => [x.k, x.milieu]), couleur: '#2ebd96', large: 2.4 }, { nom: 'depart', points: [[0, capital], [horizon, capital]], couleur: '#a3a9b6', tirets: '5 6', large: 1 }]} reperesX={[0.25, 0.5, 0.75, 1].map((f) => [Math.round(horizon * f), nombre(Math.round(horizon * f))])} lire={(k) => { const x = p.colonnes.reduce((m, q) => (Math.abs(q.k - k) < Math.abs(m.k - k) ? q : m)); return { x: x.k, texte: `Après ${nombre(x.k)} paris : ${ecrire(x.bas)} à ${ecrire(x.haut)}` }; }} />{:else}<p class="vide">Il faut au moins 30 paris pour projeter.</p>{/if}
      <p class="note">Tes paris passés, tirés au sort six cents fois. Si l’avantage disparaît, cette projection ne le saura pas.</p></div></div></div>

<style>
  .cote { display: grid; grid-template-columns: 290px minmax(0, 1fr); gap: 26px; padding: 0 18px 16px; } .reg { display: grid; gap: 12px; align-content: start; } label { display: grid; gap: 3px; color: var(--e2); } label span { display: flex; justify-content: space-between; } label b { color: var(--encre); } input { width: 100%; height: 26px; } dl { border-top: 1px solid var(--trait); padding-top: 8px; margin-top: 2px; } dl div { display: flex; justify-content: space-between; gap: 10px; min-height: 32px; align-items: center; } dt { color: var(--e2); } dd { font-weight: 700; text-align: right; } .note { color: var(--e2); font-size: 14px; margin-top: 8px; }
  @media (max-width: 1100px) { .cote { grid-template-columns: minmax(0, 1fr); padding: 0 14px 14px; } input { height: 40px; } }
</style>
