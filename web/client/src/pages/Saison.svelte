<script>
  import Chemin from '../composants/Chemin.svelte';
  import Descente from '../composants/Descente.svelte';
  import Fourchette from '../composants/Fourchette.svelte';
  import Icone from '../composants/Icone.svelte';
  import Nombre from '../composants/Nombre.svelte';
  import Pli from '../composants/Pli.svelte';
  import Segments from '../composants/Segments.svelte';
  import Trace from '../composants/Trace.svelte';
  import { creux, hasard, synthese, trouvailles } from '../lib/calculs.js';
  import { argent, etat } from '../lib/etat.svelte.js';
  import { cote, nombre, pluriel, pourcent, ton } from '../lib/format.js';
  import { NOMS } from '../lib/pages.js';
  import { ouvrir } from '../lib/mouvement.js';
  let survol = $state.raw(null), attendu = $state(false), chiffres = $state(false);
  const d = $derived(etat.retenus), s = $derived(synthese(d)), h = $derived(hasard(d)), ecart = $derived(s.gain - s.attendu), T = $derived(trouvailles(d)), bas = $derived(creux(d));
  const couleur = $derived(etat.circuit ? `var(--${{ ATP: 'atp', WTA: 'wta', Doubles: 'dbl' }[etat.circuit]})` : s.gain < 0 ? 'var(--rouge)' : 'var(--vert)');
  const duree = $derived(etat.f.per ? (etat.dernierJours(etat.f.per) ?? 'libre') : 0);
  const verdict = $derived(!h ? '' : { normal: ', c’est normal', bas: ', plus que la malchance', haut: ', la chance a aidé' }[h.etat]);
</script>

<div class="page">
  <section class="tete">
    <h1 class="cache">{NOMS.saison}</h1>
    <Chemin />
    <p class="geant"><Nombre valeur={argent(survol?.c ?? s.gain)} vif={survol !== null} /></p>
    {#if d.length}<button type="button" class="dit" aria-expanded={attendu} onclick={() => (attendu = !attendu)}>{argent(Math.abs(ecart), false)} {ecart < 0 ? 'sous' : 'au-dessus de'} l’attendu{verdict}<span class={{ la: attendu }}><Icone nom="bas" taille={15} /></span></button>
      {#if attendu}<div transition:ouvrir><p class="phrase">{#if h}Le modèle attendait <b>{argent(s.attendu)}</b>. Sur {nombre(d.length)} paris, le hasard seul fait bouger le résultat de <b>{argent(h.demi, false)}</b> dans un sens ou dans l’autre : c’est la zone claire.{:else}Le modèle attendait <b>{argent(s.attendu)}</b>. En dessous de 30 matchs, l’écart ne veut encore rien dire.{/if}</p></div>{/if}
    {:else}<p class="phrase">{etat.paris.length ? 'Aucun pari ici.' : 'La saison commence. La courbe naîtra au premier match réglé.'}</p>{/if}
  </section>

  {#if etat.paris.length}
    <section>
      <div class="courbe"><Trace paris={d} {couleur} {attendu} bind:survol choisir={(o) => (etat.fiche = o)} periode={(p) => etat.choisirPeriode(p)} /></div>
      <div class="sous">{#if etat.enCours}<Segments nom="Période" options={[[7, '7 j'], [30, '30 j'], [90, '90 j'], [0, 'Tout']]} valeur={duree} changer={(n) => etat.choisirPeriode(n ? etat.derniers(n) : null)} />{:else}<span></span>{/if}
        {#if d.length}<button type="button" class="doux plus" aria-expanded={chiffres} onclick={() => (chiffres = !chiffres)}>{pluriel(s.paris, 'pari')}<span class={{ la: chiffres }}><Icone nom="bas" taille={15} /></span></button>{/if}</div>
      {#if chiffres && d.length}<div transition:ouvrir><dl class="faits">
        <div><dt>Misé</dt><dd>{argent(s.mise, false, 0)}</dd></div><div><dt>Rendement</dt><dd class={ton(s.roi)}>{pourcent(s.roi)}</dd></div><div><dt>Attendu</dt><dd>{argent(s.attendu)}</dd></div>
        <div><dt>Gagnés</dt><dd>{nombre(s.taux)} %</dd></div><div><dt>Cote moyenne</dt><dd>{cote(s.cote)}</dd></div><div><dt>Pire baisse</dt><dd class={ton(bas.pire)}>{argent(bas.pire)}</dd></div></dl></div>{/if}
    </section>
    <Descente paris={d} />
    {#if d.length}<div class="fin">
      {#if T.juges}<Pli titre="Ce qui tient vraiment" aide={T.sorties.length ? `${pluriel(T.sorties.length, 'groupe')} sur ${T.juges} ${T.sorties.length > 1 ? 'sortent' : 'sort'} du hasard` : `Aucun des ${T.juges} groupes ne sort du hasard`}>
        <p class="phrase">Sur {T.juges} groupes, le hasard seul en ferait sortir environ {nombre(T.attendues)}. À confirmer avant de changer quoi que ce soit.</p>
        <ul class="tient">{#each T.sorties as g (g.dimension + g.nom)}<li><span>{g.nom}<small>{pluriel(g.paris, 'pari')}</small></span><Fourchette roi={g.roi} bas={g.bas} haut={g.haut} attendu={g.roiAttendu} verdict={g.verdict} /><b class={ton(g.roi)}>{pourcent(g.roi)}</b></li>{/each}</ul></Pli>{/if}
      <a class="tous" href="#paris"><span>Voir {d.length > 1 ? `les ${nombre(d.length)} paris` : 'le pari'}</span><Icone nom="droite" taille={17} /></a>
    </div>{/if}
  {/if}
</div>

<style>
  .tete { display: grid; justify-items: start; } .geant { margin: 6px 0 12px; } .dit, .plus { display: inline-flex; align-items: center; gap: 8px; min-height: 40px; color: var(--e2); transition: color 0.2s; } .dit { font-size: 19px; } .dit:hover { color: var(--encre); } .dit span, .plus span { display: grid; transition: rotate 0.4s var(--souple); } .la { rotate: 180deg; } .phrase { padding: 4px 0 8px; }
  .courbe { height: clamp(210px, 31vh, 340px); margin-bottom: 14px; } .sous { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-left: -16px; } .faits { padding: 24px 0 6px; grid-template-columns: repeat(6, auto); justify-content: space-between; }
  .tous { display: flex; align-items: center; justify-content: space-between; min-height: 72px; font-size: 19px; font-weight: 500; letter-spacing: -0.01em; text-decoration: none; padding-right: 8px; } .fin { border-bottom: 1px solid var(--trait); } .tous { border-top: 1px solid var(--trait); } .tous :global(svg) { color: var(--e2); transition: translate 0.3s var(--souple); } .tous:hover :global(svg) { translate: 4px; }
  .tient { margin-top: 14px; } .tient li { display: grid; grid-template-columns: minmax(0, 1fr) auto 84px; align-items: center; gap: 18px; min-height: 58px; } .tient small { display: block; } .tient b { text-align: right; font-weight: 500; }
  @media (max-width: 900px) { .geant { margin: 2px 0 8px; } .dit { font-size: 17px; text-align: left; } .courbe { height: 36vh; min-height: 200px; } .tient li { gap: 10px; } .faits { grid-template-columns: repeat(3, auto); } }
</style>
