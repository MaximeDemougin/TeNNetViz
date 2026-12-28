<script>
  import { tick } from 'svelte';
  import Agenda from '../composants/Agenda.svelte';
  import Chiffre from '../composants/Chiffre.svelte';
  import Choix from '../composants/Choix.svelte';
  import Circuits from '../composants/Circuits.svelte';
  import Courbe from '../composants/Courbe.svelte';
  import Forme from '../composants/Forme.svelte';
  import Liste from '../composants/Liste.svelte';
  import Occasions from '../composants/Occasions.svelte';
  import Resultats from '../composants/Resultats.svelte';
  import { argent, dateLongue, jour, nombre, pourcent, quand } from '../lib/format.js';
  import { garder, lireGarde } from '../lib/garde.js';
  import { bilan, cumuler, ilYA, parJour } from '../lib/serie.js';

  let { vue } = $props();
  const PERIODES = [{ v: 'saison', nom: 'Saison' }, { v: '90', nom: '90 jours' }, { v: '30', nom: '30 jours' }, { v: '7', nom: '7 jours' }];
  let periode = $state('saison'), surface = $state(null), survol = $state(null), circuit = $state(null);
  const AFFICHAGES = [{ v: 'complet', nom: 'Complet' }, { v: 'epure', nom: 'Épuré' }];
  let epure = $state(lireGarde('affichage') === 'epure');
  // Le total et la courbe GLISSENT d'un affichage a l'autre, si le navigateur sait faire.
  function afficher(v) {
    garder('affichage', v);
    const poser = () => { epure = v === 'epure'; if (epure) surface = null; return tick(); };
    if (document.startViewTransition && !matchMedia('(prefers-reduced-motion: reduce)').matches) document.startViewTransition(poser); else poser();
  }
  const u = $derived(vue.unites);
  // Une autre saison n'a pas les memes dates : la surface choisie n'y veut rien dire.
  // (Une valeur derivee : l'effet ne rejoue PAS a chaque actualisation.)
  const saison = $derived(vue.saison);
  $effect(() => { saison; surface = null; survol = null; });

  const CIRCUITS = ['ATP', 'WTA', 'Doubles'];
  const presents = $derived(CIRCUITS.filter((k) => vue.journees.some((x) => x.k === k)));
  const couper = (jours) => (surface ? cumuler(jours, surface.debut, surface.dernier)
    : cumuler(jours, periode === 'saison' ? null : ilYA(vue.maintenant, +periode)));
  const points = $derived(couper(parJour(vue.journees, circuit)));
  const detail = $derived(presents.map((k) => { const p = couper(parJour(vue.journees, k)), b = bilan(p); return { nom: k, points: p, gain: b.gain, paris: b.paris }; }));
  const lui = (x) => !circuit || x.circuit === circuit;
  const enJeu = $derived(vue.en_jeu.filter(lui)), forme = $derived(vue.forme.filter(lui).slice(-40));
  const resultats = $derived(vue.resultats.filter(lui).slice(0, 6)), occasions = $derived(vue.occasions.filter(lui).slice(0, 8));
  // Les memes matchs, en une ligne chacun.
  const dit = (iso) => quand(iso, vue.maintenant);
  const listes = $derived(epure && {
    jeu: enJeu.map((m) => ({ id: m.id, circuit: m.circuit, nom: m.joueur, adverse: m.adverse, lien: m.lien, quand: m.commence ? 'commencé' : m.quand ? dit(m.quand) : '—', valeur: argent(m.possible, u, true) })),
    finis: resultats.map((m) => ({ id: m.id, circuit: m.circuit, nom: m.joueur, adverse: m.camps.find((n) => n !== m.joueur), lien: m.lien, quand: dit(m.quand).split(' ').slice(0, -1).join(' ') || 'aujourd’hui', valeur: argent(m.gain, u, true), ton: m.gain >= 0 ? 'gain' : 'perte' })),
    occasions: occasions.map((m) => ({ id: m.id, circuit: m.circuit, nom: m.joueur, adverse: m.adverse, lien: m.lien, quand: dit(m.quand), valeur: `+${nombre(m.avantage, 1)}\u00a0%` })),
  });
  const lequel = $derived(circuit ? `, ${circuit}` : '');
  const s = $derived(bilan(points));
  const p = $derived(survol === null ? null : points[Math.min(survol, points.length - 1)]);
  const titre = $derived(p ? `${jour(new Date(p.t))}, ${(p.s || 'surface inconnue').toLowerCase()}`
    : surface ? `Saison ${vue.saison}, ${surface.s.toLowerCase()}${lequel}` : periode === 'saison' ? (vue.saison ? `Saison ${vue.saison}${lequel}` : 'Nouvelle saison') : `Les ${periode} derniers jours${lequel}`);
</script>

<main class={{ epure }}>
  <header><h1>{dateLongue(vue.maintenant)}</h1>
    <div class="droite">{#each vue.alertes as a (a.titre)}<p class="alerte {a.niveau}" title={a.detail}><i aria-hidden="true">!</i>{a.titre}</p>{/each}
    <Choix nom="Affichage" options={AFFICHAGES} valeur={epure ? 'epure' : 'complet'} changer={afficher} sobre={epure} /></div></header>

  <section class="saison" aria-label="Gains">
    <div class="tete">
      <p class="titre">{titre}</p>
      <Choix nom="Période" options={PERIODES} valeur={surface ? null : periode} changer={(v) => { periode = v; surface = null; survol = null; }} sobre={epure} />
    </div>
    <div class="corps">
    <div>
    <p class="chiffre geant"><Chiffre valeur={argent(p ? p.c : s.gain, u, true)} vif={p !== null} /></p>
    <dl>
      {#if p}
        <div><dt>Ce jour-là</dt><dd class={p.g >= 0 ? 'gain' : 'perte'}>{argent(p.g, u, true)}</dd></div>
        <div><dt>Attendu</dt><dd>{argent(p.ca, u, true)}</dd></div>
        <div><dt>Gagnés</dt><dd>{p.v} sur {p.n}</dd></div>
      {:else}
        <div><dt>Attendu</dt><dd>{argent(s.attendu, u, true)}</dd></div>
        <div><dt>ROI</dt><dd>{s.paris >= 30 ? pourcent(s.roi, 1, true) : 'trop tôt'}</dd></div>
        <div><dt>Gagnés</dt><dd>{nombre(s.gagnes)} sur {nombre(s.paris)}</dd></div>
      {/if}
    </dl>
    </div>
    {#if presents.length > 1}<Circuits tuiles={detail} choisi={circuit} choisir={(k) => { circuit = k; survol = null; }} unites={u} sobre={epure} />{/if}
    </div>
    {#if points.length}
      <div class="graphique"><Courbe {points} {circuit} {epure} autres={epure || circuit || presents.length < 2 ? [] : detail} surfaces={vue.surfaces} unites={u} bind:survol choisirSurface={(b) => { surface = surface?.debut === b.debut ? null : b; survol = null; }} /></div>
    {:else}
      <p class="vide">{vue.journees.length ? 'Aucun pari réglé sur cette période.' : 'La courbe part au premier match terminé.'}</p>
    {/if}
  </section>

  {#if listes}
    <section class="liste"><Liste titre="En jeu" note={enJeu.length ? `${argent(enJeu.reduce((t, m) => t + m.mise, 0), u)} engagés` : ''} lignes={listes.jeu} vide="Rien en jeu." /></section>
    <section class="liste"><Liste titre="Derniers résultats" lignes={listes.finis} vide="Pas encore de résultat." /></section>
    <section class="liste"><Liste titre="Occasions" lignes={listes.occasions} vide="Aucune en ce moment." /></section>
  {:else}
  <section class="jeu">
    {#if enJeu.length}<Agenda paris={enJeu} unites={u} maintenant={vue.maintenant} />{:else}<h2>En jeu</h2><p class="vide">Rien en jeu.</p>{/if}
  </section>

  <section class="resultats">
    <h2>Derniers résultats</h2>
    {#if forme.length}<Forme paris={forme} unites={u} /><Resultats matchs={resultats} unites={u} maintenant={vue.maintenant} />{:else}<p class="vide">Pas encore de résultat.</p>{/if}
  </section>

  <section class="occasions">
    <h2>Occasions à venir</h2>
    {#if occasions.length}<Occasions matchs={occasions} maintenant={vue.maintenant} />{:else}<p class="vide">Aucune occasion en ce moment.</p>{/if}
  </section>
  {/if}
</main>

<style>
  main { max-width: 1560px; margin: 0 auto; padding: 0 36px 90px; display: grid; grid-template-columns: minmax(0, 1.85fr) minmax(0, 1fr); gap: 56px 56px; }
  header, .saison, .occasions { grid-column: 1 / -1; }
  header { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 6px 30px; margin: 26px 0 -36px; }
  h1 { font: 800 1.7rem/1.1 var(--texte); letter-spacing: -0.02em; }
  .droite { display: flex; flex-wrap: wrap; align-items: center; gap: 10px 22px; }
  .alerte { display: flex; align-items: center; gap: 10px; font-weight: 600; background: var(--plan); border-radius: 99px; padding: 7px 18px 7px 8px; }
  .alerte i { width: 24px; height: 24px; display: grid; place-items: center; border-radius: 50%; background: var(--encre); color: var(--fond); font-style: normal; font-weight: 800; } .alerte.agir i { background: var(--perte); }
  .saison { background: var(--plan); border-radius: 32px; padding: 24px 30px 22px; }
  .tete { display: flex; justify-content: space-between; align-items: center; gap: 20px; }
  .titre { font-weight: 700; font-size: 1.2rem; }
  .corps { display: grid; grid-template-columns: auto minmax(0, 46rem); justify-content: space-between; align-items: end; gap: 24px 48px; margin: 6px 0 18px; }
  .geant { font-size: clamp(4.4rem, 8.6vw, 8.6rem); font-weight: 800; letter-spacing: -0.045em; margin-left: -5px; font-variant-numeric: normal; }
  dl { display: flex; gap: 34px; margin-top: 12px; } dt { color: var(--encre2); } dd { font-weight: 700; font-size: 1.22rem; font-variant-numeric: tabular-nums; min-width: 4.8rem; }
  .graphique { height: clamp(340px, 44vh, 440px); }
  h2 { margin-bottom: 18px; }
  .vide { color: var(--encre2); padding: 18px 0 30px; }
  @media (max-width: 1180px) { main { grid-template-columns: minmax(0, 1fr); } .corps { grid-template-columns: minmax(0, 1fr); } }
  @media (max-width: 720px) { main { padding: 0 14px 60px; gap: 42px; } header { margin: 20px 0 -28px; } .saison { border-radius: 26px; padding: 18px 16px; margin-inline: -4px; }
    .tete { flex-direction: column; align-items: flex-start; gap: 12px; } .geant { font-size: clamp(3.8rem, 19vw, 6rem); } dl { gap: 16px; justify-content: space-between; } dd { min-width: 0; font-size: 1.1rem; } .graphique { height: 350px; } }
  /* Epure : plus rien d'encadre. L'espace separe, un point dit le circuit. */
  .epure { grid-template-columns: repeat(3, minmax(0, 1fr)); max-width: 1320px; gap: 64px 64px; }
  .epure header { margin: 34px 0 -30px; } .epure h1 { font-size: 1.15rem; font-weight: 600; color: var(--encre2); letter-spacing: 0; }
  .epure .alerte { background: none; padding: 0; }
  .epure .saison { --plan: var(--fond); padding: 0; border-radius: 0; margin: 0; }
  .epure .corps { grid-template-columns: minmax(0, 1fr); gap: 14px; margin: 0 0 6px; }
  .epure .graphique { height: clamp(260px, 38vh, 380px); }
  .geant { view-transition-name: total; width: fit-content; } .graphique { view-transition-name: courbe; }
  @media (max-width: 1180px) { .epure { grid-template-columns: minmax(0, 1fr); gap: 46px; } }
  @media (max-width: 720px) { .epure { padding: 0 20px 60px; } .epure header { margin: 22px 0 -24px; } .epure .graphique { height: 270px; } }
</style>
