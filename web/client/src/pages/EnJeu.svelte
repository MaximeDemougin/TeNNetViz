<script>
  import Avis from '../composants/Avis.svelte';
  import Nombre from '../composants/Nombre.svelte';
  import { etat, precis, ramener } from '../lib/etat.svelte.js';
  import { cote, dans, instant, jourDe, date, heure, nombre, pluriel, pourcent, ton, uniques } from '../lib/format.js';
  import { ouvrir } from '../lib/mouvement.js';
  let ouvert = $state(null);
  const P = $derived(uniques(etat.suivi.en_cours, (p) => p.id + p.joueur).map((p) => ({ ...p, t: instant(p.quand), m: ramener(p.mise, p.mise), g: ramener(p.possible, p.mise), e: ramener(p.attendu, p.mise) }))), som = (l, k) => l.reduce((a, p) => a + (p[k] ?? 0), 0);
  const suivant = $derived(P.find((p) => p.t > etat.maintenant)), engage = $derived(etat.suivi.bankroll && !etat.unites ? (som(P, 'mise') / etat.suivi.bankroll) * 100 : null);
  const groupes = $derived.by(() => {
    const G = new Map(), a = jourDe(etat.maintenant);
    for (const p of P) { const j = jourDe(p.t), k = p.commence ? 'En ce moment' : j === a ? 'Aujourd’hui' : j === a + 1 ? 'Demain' : Number.isNaN(j) ? 'Heure inconnue' : date(j); if (!G.has(k)) G.set(k, []); G.get(k).push(p); }
    return [...G].sort(([x], [y]) => (y === 'En ce moment') - (x === 'En ce moment'));
  });
</script>

<div class="page">
  {#if !P.length}<section><h1>Paris en cours</h1><p class="phrase dessous">Aucun pari en attente. <a href="#a-venir">Voir les matchs à venir</a></p></section>
  {:else}
    <section><h1>Paris en cours</h1><p class="geant"><Nombre valeur={precis(som(P, 'm'), false)} /></p>
      <p class="phrase">{pluriel(P.length, 'pari')}{#if engage !== null}, <b>{nombre(engage, 1)} %</b> de la bankroll{/if}.{#if suivant}{' '}Prochain : <b>{suivant.joueur}</b>, {dans(suivant.t - etat.maintenant)}.{/if}</p></section>
    {#each groupes as [nom, liste] (nom)}<section><h2>{nom}</h2><ul>{#each liste as p (p.cle)}<li class={p.circuit}>
      <button type="button" class="rang" aria-expanded={ouvert === p.cle} onclick={() => (ouvert = ouvert === p.cle ? null : p.cle)}><i class="point"></i><span class="q">{p.joueur}<small>contre {p.adverse}</small></span><span class="h">{p.commence ? '' : heure(p.t)}</span><span class="g">{precis(p.g)}</span></button>
      {#if ouvert === p.cle}<div transition:ouvrir><div class="detail"><Avis juste={p.juste} cote={p.cote} /><dl class="faits"><div><dt>Mise</dt><dd>{precis(p.m, false)}</dd></div><div><dt>Cote prise</dt><dd>{cote(p.cote)}</dd></div><div><dt>Marge</dt><dd class={ton(p.marge)}>{pourcent(p.marge)}</dd></div></dl>
        <p class="ou"><span class="discret">{[p.circuit, p.tournoi, p.tour, p.surface].filter(Boolean).join(', ')}</span><button type="button" class="bt" onclick={() => (etat.fiche = p)}>Tout sur ce pari</button></p></div></div>{/if}</li>{/each}</ul></section>{/each}
    <p class="phrase total">Si tout gagne, <b class="v">{precis(som(P, 'g'))}</b>. Le modèle en attend <b>{precis(som(P, 'e'))}</b>.</p>
  {/if}
</div>

<style>
  .geant { margin: 14px 0 14px; } .dessous { margin-top: 10px; } h2 { color: var(--e2); font-size: 17px; font-weight: 500; margin-bottom: 4px; } .rang { grid-template-columns: 9px minmax(0, 1fr) 60px 110px; font-size: 18px; } small { font-size: 15.500px; } .h { color: var(--e2); text-align: right; }
  .detail { display: grid; gap: 22px; padding: 14px 0 30px 27px; --fond-ici: var(--fond); } .ou { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; } .total { padding-top: 4px; }
  @media (max-width: 900px) { .rang { grid-template-columns: 9px minmax(0, 1fr) 48px 86px; gap: 12px; font-size: 17px; } .detail { padding-left: 21px; } }
</style>
