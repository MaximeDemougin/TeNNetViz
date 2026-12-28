<script>
  // Le modele annonce des chances : arrivent-elles ?
  import Emo from '../composants/Emo.svelte';
  import Barres from '../composants/Barres.svelte';
  import Faits from '../composants/Faits.svelte';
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
  const colonnes = $derived([{ cle: 'nom', nom: '', dessin: true, gauche: true }, { cle: 'annonce', nom: 'Annoncés', val: (g) => g.annonce, ecrire: (g) => pourcent(g.annonce, 0, false), ton: () => 'discret' }, { cle: 'observe', nom: 'Gagnés', val: (g) => g.observe, ecrire: (g) => pourcent(g.observe, 0, false), fort: true }, { cle: 'roi', nom: 'ROI', val: (g) => g.roi, ecrire: (g) => pourcent(g.roi), plus: true }, { cle: 'attendu', nom: 'ROI attendu', val: (g) => g.roiAttendu, ecrire: (g) => pourcent(g.roiAttendu), plus: true }, { cle: 'brier', nom: 'Brier', val: (g) => g.brier, ecrire: (g) => nombre(g.brier, 4), plus: true }, { cle: 'll', nom: 'Log loss', val: (g) => g.logloss, ecrire: (g) => nombre(g.logloss, 4), plus: true }, { cle: 'ece', nom: 'ECE', val: (g) => g.ece, ecrire: (g) => pourcent(g.ece, 1, false), plus: true }, { cle: 'dit', nom: 'Verdict', val: dit, dessin: true }]);
</script>

{#snippet dessin(k, g)}{#if k === 'nom'}<span class="nom"><b><Emo de={g.nom} />{g.nom}</b><small>{pluriel(g.paris, 'pari')}</small></span>{:else}<span class="dit {dit(g) === 'juste' ? 'ok' : dit(g) === 'trop peu' ? '' : 'non'}">{dit(g)}</span>{/if}{/snippet}

<div class="tout">
  <Tete titre="Calibration" />
  {#if !n || F.length < 2}<div class="ct vide2">Il faut plus de paris pour juger le modèle.</div>
  {:else}
  <Faits faits={[{ nom: 'Annoncés', v: pourcent(n.annonce, 1, false) }, { nom: 'Gagnés', v: pourcent(n.observe, 1, false), ton: n.juste ? 'v' : 'r', dit: { titre: n.juste ? 'Il voit juste' : n.observe > n.annonce ? 'Trop prudent' : 'Trop optimiste', sous: `sur ${nombre(n.paris)} paris`, lignes: [['Écart moyen', pourcent(n.ece, 1, false)]] } }, { nom: 'Brier', v: nombre(n.brier, 4), dit: { titre: 'Contre le marché', lignes: [['Brier', `${nombre(n.brier, 4)} / ${nombre(n.brierMarche, 4)}`], ['Log loss', `${nombre(n.logloss, 4)} / ${nombre(n.loglossMarche, 4)}`]] } }]} />
  <div class="duo2">
    <div class="ct"><header><h2><Emo de="Annoncé contre arrivé" />Annoncé contre arrivé</h2><span class="dit {n.juste ? 'ok' : 'non'}">{n.juste ? 'juste' : n.observe > n.annonce ? 'trop prudent' : 'trop optimiste'}</span></header><div class="gr"><Graphe nom="Chances annoncées contre victoires observées" hauteur={300} diagonale ecrireY={pts} y0={Math.max(0, Math.min(...F.map((f) => Math.min(f.bas, f.annonce))) - 0.03)} y1={Math.min(1, Math.max(...F.map((f) => Math.max(f.haut, f.annonce))) + 0.03)} points={F.map((f) => ({ x: f.annonce, y: f.observe, bas: f.bas, haut: f.haut, titre: [['Annoncé', pts(f.annonce)], ['Gagné', pts(f.observe)], ['Paris', nombre(f.paris)]] }))} reperesX={[0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9].map((v) => [v, pts(v)])} /></div>
      <p class="note">En dessous des tirets, il est trop optimiste.</p></div>
    <div class="ct"><header><h2><Emo de="ROI par tranche de cote" />ROI par tranche de cote</h2><p class="lg"><i></i>obtenu<s></s>attendu</p></header><div class="gr"><Barres groupes={cotes} nom="ROI obtenu et attendu par tranche de cote" /></div><p class="note">Barre pâle : trop peu de paris.</p></div>
  </div>
  <div class="ct"><Onglets nom="Découper par" options={D} valeur={dim} changer={(k) => { dim = k; tri = null; }} />
    <Table {colonnes} lignes={L} cle={(g) => g.nom} {dessin} bind:tri nom="modele" titre="Le modèle, groupe par groupe" clic={(g) => etat.basculer(dim, g.nom)} choisi={(g) => etat.estFiltre(dim, g.nom)} teinter={(g) => (dim === 'Compétition' ? g.nom : '')} bulle={(g) => ({ titre: g.nom })} /></div>
  {/if}
</div>

<style>
  .vide2 { padding: 24px; color: var(--e2); } .gr { padding: 0 16px 0 8px; } .note { color: var(--e2); padding: 10px var(--bord) 22px; } .nom { display: grid; } .nom b { font-size: 17px; color: var(--c, var(--encre)); } .dit { display: inline-block; border-radius: 9px; padding: 4px 12px; color: var(--e3); } .ok { background: color-mix(in srgb, var(--vert) 15%, transparent); color: var(--vert); } .non { background: color-mix(in srgb, var(--ambre) 15%, transparent); color: var(--ambre); } .lg { display: flex; align-items: center; gap: 8px; color: var(--e2); } .lg i { width: 12px; height: 12px; border-radius: 5px; background: var(--vert); } .lg s { width: 18px; border-top: 2.5px dashed var(--bleu); margin-left: 10px; }
  @media (max-width: 1100px) { .duo2 { grid-template-columns: minmax(0, 1fr); } }
</style>
