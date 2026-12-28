<script>
  import Graphe from '../composants/Graphe.svelte';
  import Pli from '../composants/Pli.svelte';
  import Retour from '../composants/Retour.svelte';
  import Deroulant from '../composants/Deroulant.svelte';
  import { MATCHS_MIN, fiabilite, notes, pourLeModele, regrouper } from '../lib/calculs.js';
  import { etat } from '../lib/etat.svelte.js';
  import { nombre, pluriel } from '../lib/format.js';
  let dimension = $state('Compétition');
  const D = ['Compétition', 'Type de tournoi', 'Surface', 'Cote', 'Marge', 'Tour'];
  const t = $derived(pourLeModele(etat.retenus)), n = $derived(notes(t)), F = $derived(fiabilite(t)), ecart = $derived(n ? n.observe - n.annonce : 0), pts = (v) => `${nombre(v * 100)} %`;
  const L = $derived(regrouper(etat.retenus, dimension).map((g) => ({ nom: g.nom, ...notes(pourLeModele(g.liste)) })).filter((g) => g.paris >= MATCHS_MIN));
</script>

<div class="page">
  <Retour titre="Le modèle voit-il juste ?" />
  {#if !n || F.length < 2}<p class="vide">Il faut plus de paris pour juger le modèle.</p>
  {:else}
    <section class="duel"><div><p class="geant">{nombre(n.annonce, 1)}<span> %</span></p><p class="discret">annoncés</p></div><div><p class="geant">{nombre(n.observe, 1)}<span> %</span></p><p class="discret">gagnés</p></div></section>
    <p class="phrase">{n.juste ? 'L’écart tient dans la marge du hasard : il voit juste.' : ecart > 0 ? 'Il gagne plus souvent qu’il ne l’annonce : il est trop prudent.' : 'Il gagne moins souvent qu’il ne l’annonce : il est trop optimiste, et la marge affichée aussi.'}</p>
    <section><Graphe nom="Chances annoncées contre victoires observées" hauteur={360} diagonale ecrireY={pts} y0={Math.max(0, Math.min(...F.map((f) => Math.min(f.bas, f.annonce))) - 0.03)} y1={Math.min(1, Math.max(...F.map((f) => Math.max(f.haut, f.annonce))) + 0.03)} points={F.map((f) => ({ x: f.annonce, y: f.observe, bas: f.bas, haut: f.haut, titre: `Annoncé ${pts(f.annonce)}, observé ${pts(f.observe)}, ${pluriel(f.paris, 'pari')}` }))} reperesX={[0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9].map((v) => [v, pts(v)])} /></section>
    <div>
      <Pli titre="Lire ce graphique" aide="Sur la ligne, il voit juste"><p class="phrase">Chaque point réunit des paris à qui le modèle donnait à peu près la même chance. En bas, ce qu’il annonçait ; à gauche, ce qui est arrivé. Sous la ligne, il est trop optimiste. Si la barre du point touche la ligne, l’écart peut n’être que du hasard.</p><p class="phrase deuxieme">Ces paris ne sont pas tirés au sort : le modèle y voyait un avantage. Il est normal qu’il s’y trompe un peu plus souvent dans ce sens-là.</p></Pli>
      <Pli titre="Contre le marché" aide={{ mieux: 'Le modèle fait mieux', 'moins bien': 'Le marché fait mieux', egal: 'À égalité, au hasard près' }[n.marche]}><dl class="faits"><div><dt>Erreur du modèle</dt><dd>{nombre(n.brier, 4)}</dd></div><div><dt>Erreur du marché</dt><dd>{nombre(n.brierMarche, 4)}</dd></div></dl><p class="phrase deuxieme">Plus l’erreur est basse, mieux c’est.</p></Pli>
      <Pli titre="Groupe par groupe" aide="Là où il se trompe, s’il se trompe"><p class="par">Par <Deroulant nom="Découper par" options={D.map((k) => [k, k])} valeur={dimension} changer={(k) => (dimension = k)}><b>{dimension.toLowerCase()}</b></Deroulant></p>
        <ul>{#each L as g (g.nom)}<li class={dimension === 'Compétition' ? g.nom : ''}><span class="c">{g.nom}<small>{pluriel(g.paris, 'pari')}</small></span><span class="discret">{nombre(g.annonce)} % annoncés, {nombre(g.observe)} % gagnés</span><b class={g.juste ? 'discret' : g.observe > g.annonce ? 'v' : 'r'}>{g.juste ? 'juste' : g.observe > g.annonce ? 'prudent' : 'optimiste'}</b></li>{:else}<li class="vide">Aucun groupe n’a {MATCHS_MIN} paris.</li>{/each}</ul></Pli>
    </div>
  {/if}
</div>

<style>
  .duel { display: flex; flex-wrap: wrap; gap: 16px 64px; margin-bottom: -26px; } .geant { font-size: clamp(52px, 7vw, 92px); } .geant span { font-size: 0.45em; letter-spacing: -0.02em; color: var(--e2); } .deuxieme { margin-top: 12px; } .par { display: flex; align-items: center; gap: 6px; color: var(--e2); font-size: 18px; } .par b { color: var(--encre); font-weight: 500; }
  li { display: grid; grid-template-columns: minmax(0, 1fr) auto 90px; gap: 18px; align-items: center; min-height: 60px; } li small { display: block; } li b { text-align: right; font-weight: 500; } @media (max-width: 900px) { .duel { gap: 10px 34px; } .geant { font-size: 15vw; } li { grid-template-columns: minmax(0, 1fr) 84px; } li > .discret:not(b) { grid-column: 1 / -1; grid-row: 2; margin-top: -14px; padding-bottom: 8px; } }
</style>
