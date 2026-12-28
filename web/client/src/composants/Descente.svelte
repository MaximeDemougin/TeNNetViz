<script>
  // Descendre d'un cran : une rangee par groupe, avec sa petite courbe. On la
  // touche, elle devient la grande.
  import { tick } from 'svelte';
  import Brin from './Brin.svelte';
  import Deroulant from './Deroulant.svelte';
  import Icone from './Icone.svelte';
  import { regrouper } from '../lib/calculs.js';
  import { DESCENTE, argent, etat } from '../lib/etat.svelte.js';
  import { pluriel, ton } from '../lib/format.js';
  import { calme, poser, voler } from '../lib/mouvement.js';
  let { paris } = $props();
  let voulue = $state(null);
  const G = $derived(Object.fromEntries(DESCENTE.filter((k) => !etat.f.chemin.some((c) => c.dimension === k)).map((k) => [k, regrouper(paris, k)]).filter(([, l]) => l.length > 1)));
  const dimension = $derived(voulue in G ? voulue : Object.keys(G)[0]), rangs = $derived(G[dimension] ?? []), cle = $derived(`${dimension} ${etat.saison} ${etat.f.chemin.map((c) => c.nom)}`);
  async function descendre(e, g) {
    const de = e.currentTarget.querySelector('.nom').getBoundingClientRect();
    etat.plonger(dimension, g.nom); await tick();
    voler(document.querySelector('[data-bout]'), de);
    if (scrollY > 80) scrollTo({ top: 0, behavior: calme ? 'auto' : 'smooth' });
  }
</script>

{#if rangs.length}
  <section>
    <h2>Par <Deroulant nom="Descendre par" options={Object.keys(G).map((k) => [k, k])} valeur={dimension} changer={(k) => (voulue = k)}><span class="mot">{dimension.toLowerCase()}</span></Deroulant></h2>
    {#key cle}<ul>{#each rangs as g, i (g.nom)}<li in:poser|global={{ i }}><button type="button" class={['rang', dimension === 'Compétition' && g.nom]} onclick={(e) => descendre(e, g)}><span class="q"><span class="nom">{g.nom}</span><small>{pluriel(g.paris, 'pari')}</small></span><span class={['brin', dimension === 'Compétition' ? 'c' : etat.circuit ? `${etat.circuit} c` : ton(g.gain)]}><Brin paris={g.liste} /></span><span class="g {ton(g.gain)}">{argent(g.gain)}</span><span class="va"><Icone nom="droite" taille={15} /></span></button></li>{/each}</ul>{/key}
  </section>
{/if}

<style>
  h2 { display: flex; align-items: center; gap: 7px; margin-bottom: 6px; color: var(--e2); font-weight: 500; } .mot { color: var(--encre); } .rang { grid-template-columns: minmax(0, 1fr) 150px 110px 15px; min-height: 68px; font-size: 18px; gap: 22px; } .nom { display: inline-block; } small { font-size: 15px; } .va { color: var(--e3); display: grid; transition: translate 0.3s var(--souple); } .rang:hover .va { translate: 4px; } .brin { opacity: 0.85; }
  @media (max-width: 900px) { .rang { grid-template-columns: minmax(0, 1fr) 84px 84px; gap: 14px; } .va { display: none; } }
</style>
