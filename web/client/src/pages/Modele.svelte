<script>
  import Chiffre from '../composants/Chiffre.svelte';
  import Choix from '../composants/Choix.svelte';
  import Graphe from '../composants/Graphe.svelte';
  import Tableau from '../composants/Tableau.svelte';
  import { MATCHS_MIN, fiabilite, notes, pourLeModele, regrouper } from '../lib/calculs.js';
  import { etat } from '../lib/etat.svelte.js';
  import { nombre, pluriel } from '../lib/format.js';
  let dimension = $state('Compétition');
  const t = $derived(pourLeModele(etat.retenus)), n = $derived(notes(t)), F = $derived(fiabilite(t)), ecart = $derived(n ? n.observe - n.annonce : 0), pts = (v) => `${nombre(v * 100)} %`;
  const L = $derived(regrouper(etat.retenus, dimension).map((g) => ({ nom: g.nom, liste: g.liste, ...notes(pourLeModele(g.liste)) })).filter((g) => g.paris >= MATCHS_MIN));
  const colonnes = $derived([{ cle: 'nom', nom: dimension, val: (g) => g.nom, ecrire: (g) => g.nom, gauche: true, ton: () => 'c' }, { cle: 'paris', nom: 'Paris', val: (g) => g.paris, ecrire: (g) => nombre(g.paris) }, { cle: 'annonce', nom: 'Annoncé', val: (g) => g.annonce, ecrire: (g) => `${nombre(g.annonce, 1)} %`, large: true }, { cle: 'observe', nom: 'Observé', val: (g) => g.observe, ecrire: (g) => `${nombre(g.observe, 1)} %`, fort: true }, { cle: 'ecart', nom: 'Écart', val: (g) => g.observe - g.annonce, ecrire: (g) => `${nombre(g.observe - g.annonce, 1, true)} pt`, ton: (g) => (g.juste ? '' : g.observe > g.annonce ? 'v' : 'r') }, { cle: 'lecture', nom: 'Lecture', val: (g) => (g.juste ? 0 : 1), ecrire: (g) => (g.juste ? 'dans le hasard' : g.observe > g.annonce ? 'trop prudent' : 'trop optimiste'), large: true }, { cle: 'marche', nom: 'Contre le marché', val: (g) => g.brierMarche - g.brier, ecrire: (g) => ({ mieux: 'mieux', 'moins bien': 'moins bien', egal: 'à égalité' })[g.marche], ton: (g) => ({ mieux: 'v', 'moins bien': 'r', egal: '' })[g.marche], large: true }]);
</script>

<div class="page">
  <h1>Le modèle voit-il juste ?</h1>
  {#if !n || F.length < 2}<p class="vide">Il faut plus de paris pour juger le modèle.</p>
  {:else}
  <div class="quatre">
    <Chiffre teinte="bleu" icone="attendu" titre="Victoires annoncées" valeur="{nombre(n.annonce, 1)} %">en moyenne, par le modèle</Chiffre>
    <Chiffre teinte={n.juste ? 'vert' : ecart > 0 ? 'vert' : 'rouge'} icone="gain" titre="Victoires réelles" valeur="{nombre(n.observe, 1)} %">{nombre(ecart, 1, true)} points, {n.juste ? 'dans la marge du hasard' : 'au-delà du hasard'}</Chiffre>
    <Chiffre icone="balle" titre="Erreur du modèle" valeur={nombre(n.brier, 4)}>plus c'est bas, mieux c'est</Chiffre>
    <Chiffre teinte="ambre" icone="mise" titre="Erreur du marché" valeur={nombre(n.brierMarche, 4)}>{{ mieux: 'le modèle fait mieux', 'moins bien': 'le marché fait mieux', egal: 'à égalité, au hasard près' }[n.marche]}</Chiffre>
  </div>
  <section class="deux large"><div><h2>Annoncé contre observé</h2>
      <Graphe nom="Chances annoncées contre victoires observées" hauteur={380} diagonale ecrireY={pts} y0={Math.max(0, Math.min(...F.map((f) => Math.min(f.bas, f.annonce))) - 0.03)} y1={Math.min(1, Math.max(...F.map((f) => Math.max(f.haut, f.annonce))) + 0.03)} points={F.map((f) => ({ x: f.annonce, y: f.observe, bas: f.bas, haut: f.haut, titre: `Annoncé ${pts(f.annonce)}, observé ${pts(f.observe)}, ${pluriel(f.paris, 'pari')}` }))} reperesX={[0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9].map((v) => [v, pts(v)])} /></div>
    <div class="lire"><h3>Comment le lire</h3><p>Chaque point réunit des paris à qui le modèle donnait à peu près la même chance. En bas, ce qu'il annonçait ; à gauche, ce qui est arrivé.</p><p>Sur la ligne en tirets, il voit juste. <b>En dessous, il est trop optimiste</b> : la marge affichée sur le site est surestimée d'autant.</p><p>Si la barre verticale touche la ligne, l'écart peut n'être que du hasard.</p><p>Ces paris ne sont pas un tirage au sort : le modèle y voyait un avantage. Il est normal qu'il s'y trompe un peu plus souvent dans ce sens-là.</p></div></section>
  <section><h2>Par catégorie</h2><div class="ch"><Choix nom="Découper par" options={['Compétition', 'Type de tournoi', 'Surface', 'Cote', 'Marge', 'Tour']} bind:valeur={dimension} /></div>
    <Tableau {colonnes} lignes={L} cle={(g) => g.nom} titre="Le modèle par {dimension.toLowerCase()}" clic={(g) => etat.filtrerSur(dimension, g)} choisi={(g) => etat.estFiltre(dimension, g.nom)} teinter={(g) => (dimension === 'Compétition' ? g.nom : '')} vide="Aucune catégorie n'a {MATCHS_MIN} paris." /></section>
  {/if}
</div>

<style> .large { grid-template-columns: minmax(0, 1.7fr) minmax(0, 1fr); gap: 34px; } h2 { margin-bottom: 12px; } .lire { color: var(--e2); display: grid; gap: 10px; align-content: start; } .lire h3 { color: var(--encre); margin-top: 6px; } .lire b { color: var(--encre); } .ch { margin-bottom: 12px; } @media (max-width: 900px) { .large { grid-template-columns: minmax(0, 1fr); } } </style>
