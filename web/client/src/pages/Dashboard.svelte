<script>
  import Bascule from '../composants/Bascule.svelte';
  import Chiffre from '../composants/Chiffre.svelte';
  import Courbe from '../composants/Courbe.svelte';
  import Detail from '../composants/Detail.svelte';
  import EnCeMoment from '../composants/EnCeMoment.svelte';
  import Exporter from '../composants/Exporter.svelte';
  import InfoMatch from '../composants/InfoMatch.svelte';
  import Trouvailles from '../composants/Trouvailles.svelte';
  import { hasard, synthese } from '../lib/calculs.js';
  import { argent, etat } from '../lib/etat.svelte.js';
  import { date, jourDe, nombre, pourcent, ton } from '../lib/format.js';

  let mode = $state('match'), peaks = $state(true), drawdown = $state(false), zone = $state(false), survol = $state.raw(null), choisi = $state.raw(null);
  const d = $derived(etat.retenus), s = $derived(synthese(d)), h = $derived(hasard(d));
  // Trente jours jusqu'a AUJOURD'HUI, comme la ligne du dessus ; jusqu'au dernier pari pour une saison finie.
  const fin = $derived(etat.enCours ? jourDe(etat.maintenant) : d.at(-1)?.jour ?? 0), trente = $derived(synthese(d.filter((o) => o.jour > fin - 30)));
  const cumuls = $derived.by(() => { let c = 0; return new Map(d.map((o) => [o, (c += o.gain)])); });
  const montre = $derived(survol?.o ?? (cumuls.has(choisi) ? choisi : null) ?? d.at(-1) ?? null);
  /** Quatorze barres au plus pour toute la periode : la forme, pas le detail. */
  function barres(f, ecrire) {
    if (d.length < 2) return null;
    const a = d[0].jour, jours = d.at(-1).jour - a + 1, n = Math.min(14, jours), pas = jours / n, v = Array(n).fill(0);
    for (const o of d) v[Math.min(n - 1, Math.floor((o.jour - a) / pas))] += f(o);
    const hi = Math.max(0, ...v), e = hi - Math.min(0, ...v) || 1;
    return v.map((x, i) => ({ v: x, y: ((hi - Math.max(x, 0)) / e) * 100, h: Math.max(3, (Math.abs(x) / e) * 100), titre: `${date(Math.round(a + i * pas))} au ${date(Math.round(a + (i + 1) * pas - 1))} : ${ecrire(x)}` }));
  }
</script>

<div class="page">
  <h1>Les résultats TeNNet, {etat.saison === 'Toutes' ? 'toutes saisons' : etat.saison ? `saison ${etat.saison}` : 'nouvelle saison'}</h1>
  {#if etat.enCours}<EnCeMoment />{/if}

  {#if !etat.paris.length}<p class="vide">Aucun pari réglé dans cette saison. Le tableau de bord se remplira au premier match terminé.</p>
  {:else}
  <section>
    <div class="entete"><h2>Vue d'ensemble</h2>{#if etat.poses}<button type="button" class="bt" onclick={() => etat.effacer()}>{nombre(d.length)} paris filtrés, tout remettre</button>{/if}</div>
    <div class="quatre">
      <Chiffre icone="doc" titre="Total paris" valeur={nombre(s.paris)} coin="30 j : {nombre(trente.paris)}" barres={barres(() => 1, (v) => `${nombre(v)} paris`)}>{nombre(s.gagnes)} gagnés, {nombre(s.taux)} %</Chiffre>
      <Chiffre teinte="ambre" icone="mise" titre="Mises totales" valeur={argent(s.mise, false, 0)} coin="30 j : {argent(trente.mise, false, 0)}" barres={barres((o) => o.mise, (v) => argent(v, false, 0))}>en moyenne {s.paris ? argent(s.mise / s.paris, false, 1) : '—'}</Chiffre>
      <Chiffre teinte={s.gain < 0 ? 'rouge' : 'vert'} icone="gain" titre="Gains nets" valeur={argent(s.gain)} coin="30 j : {argent(trente.gain)}" barres={barres((o) => o.gain, argent)}>ROI <b class={ton(s.roi)}>{pourcent(s.roi)}</b>, <b class={ton(s.gain - s.attendu)}>{argent(s.gain - s.attendu)}</b> vs attendu</Chiffre>
      <Chiffre teinte="bleu" icone="attendu" titre="Gains attendus" valeur={argent(s.attendu)} coin="30 j : {argent(trente.attendu)}" barres={barres((o) => o.attendu, argent)}>{pourcent(s.roiAttendu)} des mises</Chiffre>
    </div>
  </section>

  <section class="sept">
    <div>
      <h2>Évolution des gains nets</h2>
        <div class="ligne sous"><select aria-label="Afficher" bind:value={mode}><option value="match">Par match</option><option value="horaire">Par horaire</option><option value="jour">Par jour</option></select><Bascule bind:allume={peaks}>Peaks</Bascule><Bascule bind:allume={drawdown}>Drawdown</Bascule><Bascule bind:allume={zone}>Part du hasard</Bascule></div>
      <Courbe paris={d} {mode} {peaks} {drawdown} hasard={zone} bind:survol {choisi} choisir={(o) => (choisi = choisi === o ? null : o)} periode={(p) => (etat.f.per = p)} />
      <p class="phrase dessous">{#if h}{#if h.etat === 'normal'}L'écart avec l'attendu (<b>{argent(h.ecart)}</b>) est <b>normal</b> : sur {nombre(d.length)} paris, le hasard seul le fait bouger de {argent(h.demi, false)} dans un sens ou dans l'autre.{:else if h.etat === 'bas'}<b class="r">{argent(h.ecart)}</b> contre l'attendu : la malchance seule l'explique mal, elle ne fait pas perdre plus de {argent(h.demi, false)} neuf fois sur dix. L'avantage estimé est sans doute trop optimiste.{:else}<b class="v">{argent(h.ecart)}</b> contre l'attendu : c'est plus que ce que la chance donne d'habitude ({argent(h.demi, false)}). Ne compte pas dessus pour la suite.{/if}{:else}Il faut au moins 30 matchs pour dire si l'écart avec l'attendu est normal.{/if} Glisse sur la courbe pour choisir une période.</p>
    </div>
    <div><h2>Info match</h2><p class="ligne sous discret">{survol ? 'sous le curseur' : montre && montre === choisi ? 'pari choisi' : 'dernier pari réglé'}</p>
      {#if montre}<InfoMatch pari={montre} cumul={cumuls.get(montre)} />{:else}<p class="vide">Aucun pari avec ces filtres.</p>{/if}</div>
  </section>

  <section><div class="entete"><h2>Détail des paris</h2><div class="ligne"><a class="bt" href="#historique">Voir chaque pari</a><Exporter paris={d} /></div></div><Detail paris={d} /></section>
  <section><h2 class="t">Ce qui sort du hasard</h2><Trouvailles paris={d} /></section>
  {/if}
</div>

<style>
  .sept { display: grid; grid-template-columns: minmax(0, 1.85fr) minmax(0, 1fr); gap: 28px; } .sous { min-height: 38px; margin: 8px 0 12px; } .dessous { margin-top: 12px; } .t { margin-bottom: 10px; }
  @media (max-width: 1100px) { .sept { grid-template-columns: minmax(0, 1fr); } }
</style>
