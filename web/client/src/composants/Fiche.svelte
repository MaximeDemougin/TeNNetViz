<script>
  // Tout sur un pari ou un match : l'argent, l'avis du modele face au marche,
  // le passe du joueur, et ce que le modele a regarde.
  import Icone from './Icone.svelte';
  import { fiche } from '../lib/api.js';
  import { sansAccents, synthese } from '../lib/calculs.js';
  import { argent, etat, precis, ramener } from '../lib/etat.svelte.js';
  import { cote, date, heure, instant, jourDe, nombre, pluriel, pourcent, quand, ton } from '../lib/format.js';
  let { sujet } = $props();
  let boite, detail = $state.raw(null), erreur = $state(''), q = $state('');

  const regle = $derived('rang' in sujet), venir = $derived('a' in sujet && 'b' in sujet), t = $derived(regle ? sujet.t : instant(sujet.quand));
  const meilleur = $derived(venir ? ((sujet.a.marge ?? -99) >= (sujet.b.marge ?? -99) ? sujet.a : sujet.b) : null);
  const joueur = $derived(venir ? meilleur.nom : sujet.joueur), adverse = $derived(venir ? (meilleur === sujet.a ? sujet.b : sujet.a).nom : sujet.adverse);
  const prise = $derived(venir ? meilleur.prix : sujet.cote), juste = $derived(venir ? meilleur.juste : sujet.juste), marge = $derived(venir ? meilleur.marge : sujet.marge);
  const camps = $derived(venir ? [sujet.a.nom, sujet.b.nom] : sujet.match.split(' - '));
  const autres = $derived(etat.paris.filter((o) => o.joueur === joueur && o.rang !== sujet.rang)), bilan = $derived(synthese(autres));
  const mesures = $derived((detail?.mesures ?? []).filter((m) => sansAccents(m.nom).includes(sansAccents(q))));
  const large = $derived(new Map((detail?.mesures ?? []).map((m) => [m.nom, Math.max(Math.abs(m.a ?? 0), Math.abs(m.b ?? 0)) || 1])));
  const D = $derived(regle ? sujet : { mise: ramener(sujet.mise, sujet.mise), possible: ramener(sujet.possible, sujet.mise) });

  $effect(() => {
    boite.showModal();
    let ici = true;
    fiche(sujet).then((d) => ici && (detail = d)).catch((x) => ici && (erreur = x.message));
    return () => { ici = false; };
  });
  const fermer = () => (etat.fiche = null);
</script>

<dialog bind:this={boite} class={sujet.circuit} onclose={fermer} onclick={(e) => e.target === boite && boite.close()} aria-label="Fiche : {joueur} contre {adverse}">
  <div class="dedans">
    <button type="button" class="x" aria-label="Fermer la fiche" onclick={() => boite.close()}><Icone nom="fermer" taille={18} /></button>
    <h2>{joueur}</h2><p class="vs">contre {adverse}</p>
    <p class="ou"><span class="c">{sujet.circuit}</span>, {[sujet.tournoi, sujet.niveau, sujet.tour, sujet.surface].filter(Boolean).join(', ')}<br />{regle ? `${date(jourDe(t), true)}, ${heure(t)}` : quand(t, etat.maintenant)}{sujet.score ? `, ${sujet.score}` : sujet.commence ? ', en cours' : ''}</p>
    <dl class="gros">
      {#if venir}<div><dt>{meilleur.ok ? 'Opportunité' : 'Meilleure cote'}</dt><dd>{cote(prise)}</dd></div>{:else}<div><dt>Mise</dt><dd class="a">{precis(D.mise, false)}</dd></div>{/if}
      <div><dt>Marge</dt><dd class={venir ? ton(marge) : 'b'}>{pourcent(marge)}</dd></div>
      {#if regle}<div><dt>Résultat</dt><dd class={ton(sujet.gain)}>{precis(sujet.gain)}</dd></div>{:else if venir}<div><dt>Chance estimée</dt><dd>{juste ? `${nombre(100 / juste)} %` : '—'}</dd></div>{:else}<div><dt>Gain potentiel</dt><dd class="v">{precis(D.possible)}</dd></div>{/if}
    </dl>
    <p class="phrase">{venir ? 'Cote' : 'Cote prise'} <b>{cote(prise)}</b> pour une cote juste de <b>{cote(juste)}</b>{#if juste && prise}&nbsp;: le modèle lui donne <b>{nombre(100 / juste)} %</b> de chances, la cote <b>{nombre(100 / prise)} %</b>{/if}.{#if venir && meilleur.exchange}{' '}La marge est nette de la commission OrbitX.{/if}</p>

    {#if detail && (detail.modele.length || detail.marche.length)}
      <h3>Modèle et marché</h3>
      <table><thead><tr><th></th><th>{camps[0]}</th><th>{camps[1]}</th></tr></thead><tbody>
        {#each detail.modele as l (l.nom)}<tr><td>Modèle, {l.nom.toLowerCase()}</td><td>{cote(l.a)}</td><td>{cote(l.b)}</td></tr>{/each}{#each detail.marche as l (l.nom)}<tr><td>Marché, {l.nom.toLowerCase()}</td><td>{cote(l.a)}</td><td>{cote(l.b)}</td></tr>{/each}</tbody></table>
    {/if}

    <h3>{joueur}, cette saison</h3>
    {#if autres.length}
      <p class="discret">{pluriel(bilan.paris, 'autre pari', 'autres paris')}, {pluriel(bilan.gagnes, 'gagné')}, <b class={ton(bilan.gain)}>{argent(bilan.gain)}</b></p>
      <ul>{#each [...autres].reverse().slice(0, 6) as o (o.rang)}<li><button type="button" onclick={() => (etat.fiche = o)}><span>{date(o.jour)}</span><span>{o.adverse}</span><span>{cote(o.cote)}</span><b class={ton(o.gain)}>{precis(o.gain)}</b></button></li>{/each}</ul>
    {:else}<p class="discret">Aucun autre pari sur ce joueur.</p>{/if}

    <h3>Ce que le modèle a regardé</h3>
    {#if erreur}<p class="discret">{erreur}</p>
    {:else if !detail}<p class="discret">Lecture…</p>
    {:else if !detail.mesures.length}<p class="discret">Aucune mesure enregistrée pour ce match.</p>
    {:else}
      {#if detail.mesures.length > 8}<input class="champ" type="search" placeholder="Chercher une mesure" aria-label="Chercher une mesure" bind:value={q} />{/if}
      <div class="mesures"><p class="tete"><span>{camps[0]}</span><span>{camps[1]}</span></p>
        {#each mesures as m (m.nom)}<div class="m"><b class={{ plus: m.a > m.b }}>{nombre(m.a, 2)}</b><i style:--l="{(Math.abs(m.a ?? 0) / large.get(m.nom)) * 100}%"></i><span>{m.nom.replaceAll('_', ' ')}</span><i class="d" style:--l="{(Math.abs(m.b ?? 0) / large.get(m.nom)) * 100}%"></i><b class={{ plus: m.b > m.a }}>{nombre(m.b, 2)}</b></div>{:else}<p class="discret">Aucune mesure de ce nom.</p>{/each}</div>
    {/if}
    {#if sujet.lien || (regle && !etat.demo)}<p class="liens"><a class="bt" href={sujet.lien ?? `https://www.flashscore.fr/match/${encodeURIComponent(sujet.id)}`} target="_blank" rel="noopener noreferrer">Voir sur Flashscore</a></p>{/if}
  </div>
</dialog>

<style>
  dialog { position: fixed; inset: 0 0 0 auto; width: min(480px, 100vw); height: 100dvh; max-height: none; max-width: none; margin: 0; padding: 0; border: 0; border-left: 1px solid var(--trait2); background: #16181e; color: inherit; overflow-y: auto; animation: entrer 0.24s cubic-bezier(0.2, 0.9, 0.3, 1); } dialog::backdrop { background: rgb(0 0 0 / 0.55); }
  @keyframes entrer { from { transform: translateX(40px); opacity: 0; } }
  .dedans { position: relative; padding: 22px 24px 40px; } .x { position: absolute; top: 14px; right: 14px; width: 42px; height: 42px; display: grid; place-items: center; color: var(--e2); border-radius: 8px; } .x:hover { background: var(--leve); color: #fff; }
  h2 { font-size: 26px; padding-right: 44px; } .vs { font-size: 18px; color: var(--e2); } .ou { color: var(--e2); margin-top: 8px; } h3 { margin: 26px 0 8px; }
  .gros { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin: 18px 0 14px; padding: 14px 0; border-block: 1px solid var(--trait); } dt { color: var(--e2); font-size: 15px; } dd { font-size: 23px; font-weight: 700; white-space: nowrap; }
  table { width: 100%; border-collapse: collapse; } th, td { text-align: right; padding: 7px 0; border-top: 1px solid var(--trait); } th { border: 0; font-weight: 400; color: var(--e2); } td:first-child { text-align: left; color: var(--e2); } td + td { font-weight: 600; }
  li button { display: grid; grid-template-columns: 62px minmax(0, 1fr) 44px 78px; gap: 10px; align-items: center; width: calc(100% + 16px); margin: 0 -8px; padding: 0 8px; min-height: 36px; border-radius: 8px; } li button:hover { background: var(--leve); } li span { color: var(--e2); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; } li b { text-align: right; }
  .champ { width: 100%; margin-bottom: 8px; } .tete { display: flex; justify-content: space-between; color: var(--e2); font-size: 15px; padding-bottom: 4px; }
  .m { display: grid; grid-template-columns: 58px 1fr minmax(96px, auto) 1fr 58px; gap: 9px; align-items: center; min-height: 32px; border-top: 1px solid var(--trait); } .m span { text-align: center; color: var(--e2); font-size: 15px; } .m b { font-weight: 400; } .m b:last-child { text-align: right; } .m .plus { font-weight: 600; color: #fff; } i { height: 5px; border-radius: 5px; background: linear-gradient(90deg, transparent calc(100% - var(--l)), #6b7280 0); } i.d { background: linear-gradient(270deg, transparent calc(100% - var(--l)), #6b7280 0); } .plus + i, i:has(+ .plus) { filter: brightness(1.7); }
  .liens { margin-top: 24px; }
  @media (max-width: 600px) { dialog { inset: auto 0 0; width: 100vw; height: auto; max-height: 90dvh; border-left: 0; border-radius: 18px 18px 0 0; } @keyframes entrer { from { transform: translateY(60px); opacity: 0; } } .dedans { padding: 20px 18px 36px; } li button { min-height: 44px; } }
</style>
