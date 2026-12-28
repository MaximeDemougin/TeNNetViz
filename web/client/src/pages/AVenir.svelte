<script>
  import Avis from '../composants/Avis.svelte';
  import Nombre from '../composants/Nombre.svelte';
  import Segments from '../composants/Segments.svelte';
  import { sansAccents } from '../lib/calculs.js';
  import { etat } from '../lib/etat.svelte.js';
  import { cote, heure, instant, jourDe, date, nombre, pourcent, ton, uniques } from '../lib/format.js';
  import { ouvrir } from '../lib/mouvement.js';
  let vue = $state('prendre'), ouvert = $state(null), q = $state('');
  // Le cote qui compte d'abord : celui que le modele prefere au prix du marche.
  const M = $derived(uniques(etat.suivi.a_venir ?? [], (m) => m.id).map((m) => { const [x, y] = (m.a.marge ?? -99) >= (m.b.marge ?? -99) ? [m.a, m.b] : [m.b, m.a]; return { ...m, x, y, t: instant(m.quand), ok: m.a.ok || m.b.ok, texte: sansAccents(`${m.a.nom} ${m.b.nom} ${m.tournoi}`) }; }));
  const L = $derived({ prendre: M.filter((m) => m.ok && !m.parie), faits: M.filter((m) => m.ok && m.parie), tous: M }), V = $derived(vue === 'tous' ? M.filter((m) => m.texte.includes(sansAccents(q.trim()))) : L[vue]);
  const groupes = $derived.by(() => { const G = new Map(), a = jourDe(etat.maintenant); for (const m of V) { const j = jourDe(m.t), k = j <= a ? 'Aujourd’hui' : j === a + 1 ? 'Demain' : date(j); if (!G.has(k)) G.set(k, []); G.get(k).push(m); } return [...G]; });
</script>

<div class="page">
  <section><h1>Matchs à venir</h1>
    {#if etat.suivi.a_venir === null}<p class="phrase dessous">Les matchs à venir sont illisibles pour l’instant. Le reste du site n’est pas touché.</p>
    {:else}<p class="geant"><Nombre valeur={nombre(L.prendre.length)} /></p><p class="phrase">{L.prendre.length > 1 ? 'opportunités encore à prendre' : 'opportunité encore à prendre'}, cotes lues à {heure(instant(etat.suivi.cotes_maj))}.</p>{/if}</section>
  {#if M.length}<section>
    <div class="choix"><Segments nom="Matchs" options={[['prendre', 'À prendre', L.prendre.length], ['faits', 'Déjà pariées', L.faits.length], ['tous', 'Tous', M.length]]} valeur={vue} changer={(v) => { vue = v; ouvert = null; }} />{#if vue === 'tous'}<div class="cherche" transition:ouvrir><input class="champ" type="search" placeholder="Joueur ou tournoi" aria-label="Chercher un joueur ou un tournoi" bind:value={q} /></div>{/if}</div>
    {#each groupes as [nom, liste] (nom)}<h2>{nom}</h2><ul>{#each liste as m (m.cle)}<li class={m.circuit}>
      <button type="button" class={['rang', { faible: !m.ok }]} aria-expanded={ouvert === m.cle} onclick={() => (ouvert = ouvert === m.cle ? null : m.cle)}><i class="point"></i><span class="q">{m.x.nom}<small>contre {m.y.nom}</small></span><span class="h">{heure(m.t)}</span><span class="k">{cote(m.x.prix)}</span><span class="g {m.ok ? 'v' : 'discret'}">{pourcent(m.x.marge)}</span></button>
      {#if ouvert === m.cle}<div transition:ouvrir><div class="detail"><Avis juste={m.x.juste} cote={m.x.prix} />
        <dl class="faits">{#each [m.x, m.y] as p, i (i)}<div><dt>{p.nom}</dt><dd>{cote(p.prix)} <small class={ton(p.marge)}>{pourcent(p.marge)}</small></dd></div>{/each}</dl>
        <p class="ou"><span class="discret">{[m.circuit, m.tournoi, m.tour, m.surface].filter(Boolean).join(', ')}{m.parie ? ', déjà parié' : ''}</span><button type="button" class="bt" onclick={() => (etat.fiche = m)}>Tout sur ce match</button></p></div></div>{/if}</li>{/each}</ul>
    {:else}<p class="vide">{vue === 'prendre' ? 'Tout ce qui valait le coup est déjà parié.' : 'Aucun match ici.'}</p>{/each}
  </section>{/if}
</div>

<style>
  .geant { margin: 14px 0 10px; } .dessous { margin-top: 10px; } .choix { margin: 0 0 6px -16px; } .cherche { padding: 12px 0 0 16px; } .champ { width: min(320px, 100%); } h2 { color: var(--e2); font-size: 17px; font-weight: 500; margin: 22px 0 4px; }
  .rang { grid-template-columns: 9px minmax(0, 1fr) 54px 60px 84px; font-size: 18px; } .q small { font-size: 15.500px; } .h, .k { color: var(--e2); text-align: right; } .faible .q { color: var(--e2); } .detail { display: grid; gap: 22px; padding: 14px 0 30px 27px; --fond-ici: var(--fond); } dd small { font-size: 16px; } .ou { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; }
  @media (max-width: 900px) { .rang { grid-template-columns: 9px minmax(0, 1fr) 48px 74px; gap: 12px; font-size: 17px; } .k { display: none; } .detail { padding-left: 21px; } .choix :global(button) { padding: 0 11px; } }
</style>
