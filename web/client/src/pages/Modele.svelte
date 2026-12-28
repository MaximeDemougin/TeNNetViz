<script>
  // Le modele annonce des chances : arrivent-elles ?
  import Barres from '../composants/Barres.svelte';
  import Carte from '../composants/Carte.svelte';
  import Graphe from '../composants/Graphe.svelte';
  import Onglets from '../composants/Onglets.svelte';
  import Table from '../composants/Table.svelte';
  import Tete from '../composants/Tete.svelte';
  import { MATCHS_MIN, fiabilite, notes, pourLeModele, regrouper } from '../lib/calculs.js';
  import { etat } from '../lib/etat.svelte.js';
  import { nombre, pluriel, pourcent } from '../lib/format.js';
  const D = [['Surface', 'Surface'], ['Compétition', 'Compétition'], ['Tour', 'Tour'], ['Type de tournoi', 'Tournoi'], ['Cote', 'Cote'], ['Marge', 'Marge']];
  let dim = $state('Surface'), tri = $state.raw(null);
  const t = $derived(pourLeModele(etat.retenus)), n = $derived(notes(t)), F = $derived(fiabilite(t)), pts = (v) => `${nombre(v * 100)} %`, cotes = $derived(regrouper(etat.retenus, 'Cote').filter((g) => g.roi !== null));
  const L = $derived(regrouper(etat.retenus, dim).map((g) => ({ nom: g.nom, roi: g.roi, roiAttendu: g.roiAttendu, ...notes(pourLeModele(g.liste)) })).filter((g) => g.paris));
  const dit = (g) => (g.paris < MATCHS_MIN ? 'trop peu' : g.juste ? 'juste' : g.observe > g.annonce ? 'trop prudent' : 'trop optimiste');
  const colonnes = $derived([{ cle: 'nom', nom: D.find(([k]) => k === dim)[1], val: (g) => g.nom, ecrire: (g) => g.nom, gauche: true, fort: true, ton: () => (dim === 'Compétition' ? 'c' : '') }, { cle: 'paris', nom: 'Paris', val: (g) => g.paris, ecrire: (g) => nombre(g.paris) }, { cle: 'annonce', nom: 'Annoncés', val: (g) => g.annonce, ecrire: (g) => pourcent(g.annonce, 1, false), ton: () => 'b' }, { cle: 'observe', nom: 'Gagnés', val: (g) => g.observe, ecrire: (g) => pourcent(g.observe, 1, false) }, { cle: 'dit', nom: 'Le modèle est', val: dit, dessin: true, gauche: false }, { cle: 'roi', nom: 'ROI', val: (g) => g.roi, ecrire: (g) => pourcent(g.roi), ton: (g) => (g.paris < MATCHS_MIN ? 'discret' : g.roi < 0 ? 'r' : 'v'), classe: 'large' }, { cle: 'attendu', nom: 'ROI attendu', val: (g) => g.roiAttendu, ecrire: (g) => pourcent(g.roiAttendu), ton: () => 'b', classe: 'large' }, { cle: 'brier', nom: 'Brier', val: (g) => g.brier, ecrire: (g) => nombre(g.brier, 4), classe: 'large' }, { cle: 'll', nom: 'Log loss', val: (g) => g.logloss, ecrire: (g) => nombre(g.logloss, 4), classe: 'moyen' }, { cle: 'ece', nom: 'ECE', val: (g) => g.ece, ecrire: (g) => pourcent(g.ece, 1, false), classe: 'moyen' }]);
  const contre = (a, b) => (Math.abs(a - b) < 5e-5 ? 'à égalité avec le marché' : `marché ${nombre(b, 4)}, ${a < b ? 'mieux' : 'moins bien'}`);
</script>

{#snippet dessin(k, g)}<span class="dit {dit(g) === 'juste' ? 'ok' : dit(g) === 'trop peu' ? '' : 'non'}">{dit(g)}</span>{/snippet}

<div class="tout">
  <Tete titre="Calibration" />
  {#if !n || F.length < 2}<div class="ct vide2">Il faut plus de paris pour juger le modèle.</div>
  {:else}
  <div class="k4">
    <Carte teinte={n.juste ? 'vert' : 'rouge'} icone="attendu" titre="Paris gagnés" valeur={pourcent(n.observe, 1, false)}>{pourcent(n.annonce, 1, false)} annoncés, {n.juste ? 'il voit juste' : n.observe > n.annonce ? 'trop prudent' : 'trop optimiste'}</Carte>
    <Carte teinte="bleu" icone="balle" titre="Erreur (Brier)" valeur={nombre(n.brier, 4)}>{contre(n.brier, n.brierMarche)}</Carte>
    <Carte teinte="bleu" icone="balle" titre="Log loss" valeur={nombre(n.logloss, 4)}>{contre(n.logloss, n.loglossMarche)}</Carte>
    <Carte teinte="ambre" icone="horloge" titre="Écart moyen (ECE)" valeur={pourcent(n.ece, 1, false)}>entre l’annoncé et l’arrivé, sur {nombre(n.paris)} paris</Carte>
  </div>
  <div class="duo2">
    <div class="ct"><header><h2>Annoncé contre arrivé</h2><p class="discret">sur les tirets, il voit juste</p></header><div class="gr"><Graphe nom="Chances annoncées contre victoires observées" hauteur={300} diagonale ecrireY={pts} y0={Math.max(0, Math.min(...F.map((f) => Math.min(f.bas, f.annonce))) - 0.03)} y1={Math.min(1, Math.max(...F.map((f) => Math.max(f.haut, f.annonce))) + 0.03)} points={F.map((f) => ({ x: f.annonce, y: f.observe, bas: f.bas, haut: f.haut, titre: `Annoncé ${pts(f.annonce)}, arrivé ${pts(f.observe)}, ${pluriel(f.paris, 'pari')}` }))} reperesX={[0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9].map((v) => [v, pts(v)])} /></div>
      <p class="note">En bas, les chances annoncées ; à gauche, les paris gagnés. Sous les tirets, le modèle est trop optimiste. Si la barre d’un point touche les tirets, l’écart peut n’être que du hasard.</p></div>
    <div class="ct"><header><h2>ROI par tranche de cote</h2><p class="lg"><i></i>obtenu<s></s>attendu</p></header><div class="gr"><Barres groupes={cotes} nom="ROI obtenu et attendu par tranche de cote" /></div><p class="note">Une barre pâle repose sur moins de {MATCHS_MIN} paris : elle ne prouve rien.</p></div>
  </div>
  <div class="ct"><Onglets nom="Découper par" options={D} valeur={dim} changer={(k) => { dim = k; tri = null; }} />
    <Table {colonnes} lignes={L} cle={(g) => g.nom} {dessin} bind:tri titre="Le modèle, groupe par groupe" clic={(g) => etat.basculer(dim, g.nom)} choisi={(g) => etat.estFiltre(dim, g.nom)} teinter={(g) => (dim === 'Compétition' ? g.nom : '')} /></div>
  {/if}
</div>

<style>
  .vide2 { padding: 18px; color: var(--e2); } .gr { padding: 0 14px 0 6px; } .note { color: var(--e2); font-size: 14px; padding: 8px 18px 16px; } .dit { display: inline-block; border-radius: 7px; padding: 2px 9px; font-size: 14px; background: var(--leve); color: var(--e2); } .ok { background: rgb(46 189 150 / 0.16); color: var(--vert); } .non { background: rgb(251 191 36 / 0.16); color: var(--ambre); } .lg { display: flex; align-items: center; gap: 7px; color: var(--e2); font-size: 14px; } .lg i { width: 12px; height: 12px; border-radius: 4px; background: var(--vert); } .lg s { width: 18px; border-top: 2px dashed var(--bleu); margin-left: 10px; }
  @media (max-width: 1100px) { .duo2 { grid-template-columns: minmax(0, 1fr); } }
</style>
