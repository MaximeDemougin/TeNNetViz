<script>
  import Chiffre from '../composants/Chiffre.svelte';
  import Choix from '../composants/Choix.svelte';
  import Courbe from '../composants/Courbe.svelte';
  import Forme from '../composants/Forme.svelte';
  import Occasions from '../composants/Occasions.svelte';
  import Reseau from '../composants/Reseau.svelte';
  import Resultats from '../composants/Resultats.svelte';
  import { argent, dateLongue, jour, nombre, pluriel, pourcent } from '../lib/format.js';
  import { bilan, cumuler, ilYA } from '../lib/serie.js';

  let { vue } = $props();
  const PERIODES = [{ v: 'saison', nom: 'Saison' }, { v: '90', nom: '90 jours' }, { v: '30', nom: '30 jours' }, { v: '7', nom: '7 jours' }];
  let periode = $state('saison'), surface = $state(null), survol = $state(null);
  const u = $derived(vue.unites);
  // Une autre saison n'a pas les memes dates : la surface choisie n'y veut rien dire.
  // (Une valeur derivee : l'effet ne rejoue PAS a chaque actualisation.)
  const saison = $derived(vue.saison);
  $effect(() => { saison; surface = null; survol = null; });

  const points = $derived(surface ? cumuler(vue.journees, surface.debut, surface.dernier)
    : cumuler(vue.journees, periode === 'saison' ? null : ilYA(vue.maintenant, +periode)));
  const s = $derived(bilan(points));
  const p = $derived(survol === null ? null : points[Math.min(survol, points.length - 1)]);
  const titre = $derived(p ? `${jour(new Date(p.t))}, ${(p.s || 'surface inconnue').toLowerCase()}`
    : surface ? `Saison ${vue.saison}, ${surface.s.toLowerCase()}` : periode === 'saison' ? (vue.saison ? `Saison ${vue.saison}` : 'Nouvelle saison') : `Les ${periode} derniers jours`);
  const engages = $derived(vue.en_jeu);
</script>

<main>
  <header><h1>{dateLongue(vue.maintenant)}</h1>
    {#each vue.alertes as a (a.titre)}<p class="alerte {a.niveau}" title={a.detail}><i></i>{a.titre}</p>{/each}</header>

  <section class="saison" aria-label="Gains">
    <div class="tete">
      <div>
        <p class="titre">{titre}</p>
        <p class="chiffre geant"><Chiffre valeur={argent(p ? p.c : s.gain, u, true)} vif={p !== null} /></p>
      </div>
      <Choix nom="Période" options={PERIODES} valeur={surface ? null : periode} changer={(v) => { periode = v; surface = null; survol = null; }} />
    </div>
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
    {#if points.length}
      <div class="graphique"><Courbe {points} surfaces={vue.surfaces} unites={u} bind:survol choisirSurface={(b) => { surface = surface?.debut === b.debut ? null : b; survol = null; }} /></div>
    {:else}
      <p class="vide">{vue.journees.length ? 'Aucun pari réglé sur cette période.' : 'La courbe part au premier match terminé.'}</p>
    {/if}
  </section>

  <section class="jeu">
    <h2>En jeu</h2>
    {#if engages.length}<Reseau paris={engages} unites={u} maintenant={vue.maintenant} />{:else}<p class="vide">Rien en jeu.</p>{/if}
  </section>

  <section class="resultats">
    <h2>Derniers résultats</h2>
    {#if vue.forme.length}<Forme paris={vue.forme} unites={u} /><Resultats matchs={vue.resultats} unites={u} maintenant={vue.maintenant} />{:else}<p class="vide">Pas encore de résultat.</p>{/if}
  </section>

  <section class="occasions">
    <h2>Occasions à venir</h2>
    {#if vue.occasions.length}<Occasions matchs={vue.occasions} maintenant={vue.maintenant} />{:else}<p class="vide">Aucune occasion en ce moment.</p>{/if}
  </section>
</main>

<style>
  main { max-width: 1560px; margin: 0 auto; padding: 0 36px 90px; display: grid; grid-template-columns: minmax(0, 1.72fr) minmax(0, 1fr); gap: 56px 64px; }
  header, .saison, .occasions { grid-column: 1 / -1; }
  header { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 6px 30px; margin: 24px 0 -38px; }
  h1 { font: 700 1.35rem/1.2 var(--texte); color: var(--encre2); }
  .alerte { display: flex; align-items: center; gap: 10px; font-weight: 600; }
  .alerte i { width: 14px; height: 14px; border-radius: 50%; border: 3px solid var(--alerte); } .alerte.agir i { border-color: var(--perte); background: var(--perte); }
  .saison { background: var(--plan); border-radius: 8px 72px 72px 8px; padding: 24px 34px 20px; }
  .tete { display: flex; justify-content: space-between; align-items: flex-start; gap: 20px; }
  .titre { font-weight: 600; font-size: 1.12rem; }
  .geant { font-size: clamp(5rem, 11vw, 10.4rem); font-weight: 800; letter-spacing: -0.012em; margin: 4px 0 0 -4px; }
  dl { display: flex; gap: 44px; margin: 6px 0 4px; } dt { color: var(--encre2); } dd { font-weight: 700; font-size: 1.22rem; font-variant-numeric: tabular-nums; min-width: 5.2rem; }
  .graphique { height: clamp(340px, 44vh, 440px); }
  h2 { margin-bottom: 20px; }
  .vide { color: var(--encre2); padding: 18px 0 30px; }
  @media (max-width: 1080px) { main { grid-template-columns: minmax(0, 1fr); } .saison { border-radius: 8px 44px 44px 8px; } }
  @media (max-width: 720px) { main { padding: 0 16px 60px; gap: 44px; } header { margin: 20px 0 -28px; } .saison { margin: 0 -16px; border-radius: 0; padding: 20px 16px; }
    .tete { flex-direction: column; gap: 14px; } .geant { font-size: clamp(4.6rem, 25vw, 7.5rem); } dl { gap: 18px; justify-content: space-between; } dd { min-width: 0; font-size: 1.1rem; } .graphique { height: 360px; } }
</style>
