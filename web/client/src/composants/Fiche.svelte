<script>
  // Tout sur un pari ou un match. D'abord le resultat et l'avis du modele ; le
  // reste s'ouvre un pli a la fois.
  import Avis from './Avis.svelte';
  import Feuille from './Feuille.svelte';
  import Pli from './Pli.svelte';
  import RangPari from './RangPari.svelte';
  import { fade } from 'svelte/transition';
  import { fiche } from '../lib/api.js';
  import { sansAccents, synthese } from '../lib/calculs.js';
  import { argent, etat, precis, ramener } from '../lib/etat.svelte.js';
  import { cote, date, heure, instant, jourDe, nombre, pluriel, pourcent, quand, ton } from '../lib/format.js';
  let { sujet } = $props();
  let detail = $state.raw(null), erreur = $state(''), q = $state(''), combien = $state(8);

  const regle = $derived('rang' in sujet), venir = $derived('a' in sujet && 'b' in sujet), t = $derived(regle ? sujet.t : instant(sujet.quand));
  const meilleur = $derived(venir ? ((sujet.a.marge ?? -99) >= (sujet.b.marge ?? -99) ? sujet.a : sujet.b) : null);
  const joueur = $derived(venir ? meilleur.nom : sujet.joueur), adverse = $derived(venir ? (meilleur === sujet.a ? sujet.b : sujet.a).nom : sujet.adverse);
  const prise = $derived(venir ? meilleur.prix : sujet.cote), juste = $derived(venir ? meilleur.juste : sujet.juste), marge = $derived(venir ? meilleur.marge : sujet.marge);
  const camps = $derived(venir ? [sujet.a.nom, sujet.b.nom] : sujet.match.split(' - '));
  const autres = $derived(etat.paris.filter((o) => o.joueur === joueur && o.rang !== sujet.rang)), bilan = $derived(synthese(autres));
  const mesures = $derived((detail?.mesures ?? []).filter((m) => sansAccents(m.nom).includes(sansAccents(q))));
  const part = (m) => { const a = Math.abs(m.a ?? 0), b = Math.abs(m.b ?? 0); return a + b ? (a / (a + b)) * 100 : 50; };
  const mise = $derived(regle ? sujet.mise : ramener(sujet.mise, sujet.mise)), possible = $derived(regle ? null : ramener(sujet.possible, sujet.mise));

  $effect(() => {
    let ici = true; detail = null; erreur = ''; q = ''; combien = 8;
    fiche(sujet).then((d) => ici && (detail = d)).catch((x) => ici && (erreur = x.message));
    return () => { ici = false; };
  });
</script>

<Feuille nom="{joueur} contre {adverse}" haut={sujet} fermer={() => (etat.fiche = null)}>
  {#key sujet}<div class={sujet.circuit} in:fade={{ duration: 260 }}>
    <h2>{joueur}</h2><p class="vs">contre {adverse}</p>
    <p class="gros {regle ? ton(sujet.gain) : venir ? ton(marge) : ''}">{regle ? precis(sujet.gain) : venir ? pourcent(marge) : precis(possible)}</p>
    <p class="discret">{regle ? `pour ${precis(mise, false)} misés` : venir ? `de marge à ${cote(prise)}${meilleur.exchange ? ', commission déduite' : ''}` : `à gagner pour ${precis(mise, false)} misés`}{sujet.score ? `, ${sujet.score}` : ''}</p>
    <div class="avis"><Avis {juste} cote={prise} /></div>
    <p class="ou"><span class="c">{sujet.circuit}</span> {[sujet.tournoi, sujet.niveau, sujet.tour, sujet.surface].filter(Boolean).join(', ')}<br />{regle ? `${date(jourDe(t), true)} à ${heure(t)}` : sujet.commence ? 'en cours' : quand(t, etat.maintenant)}{#if !venir}, marge {pourcent(marge)}{/if}</p>
    <div>
      <Pli titre="Son passé avec toi" aide={autres.length ? `${pluriel(bilan.paris, 'autre pari', 'autres paris')}, ${argent(bilan.gain)}` : 'Aucun autre pari cette saison'}>{#each [...autres].reverse().slice(0, 12) as o (o.rang)}<RangPari {o} jour sujet={false} />{:else}<p class="vide">C’est la première fois.</p>{/each}</Pli>
      {#if detail && (detail.modele.length || detail.marche.length)}<Pli titre="Modèle et marché" aide="Les cotes, côte à côte"><table><thead><tr><th></th><th>{camps[0]}</th><th>{camps[1]}</th></tr></thead><tbody>{#each detail.modele as l, i (i)}<tr><td>Modèle, {l.nom.toLowerCase()}</td><td>{cote(l.a)}</td><td>{cote(l.b)}</td></tr>{/each}{#each detail.marche as l, i (i)}<tr><td>Marché, {l.nom.toLowerCase()}</td><td>{cote(l.a)}</td><td>{cote(l.b)}</td></tr>{/each}</tbody></table></Pli>{/if}
      <Pli titre="Ce que le modèle a regardé" aide={erreur || (!detail ? 'Lecture…' : detail.mesures.length ? pluriel(detail.mesures.length, 'mesure') : 'Rien d’enregistré')}>
        {#if detail?.mesures.length > 8}<input class="champ" type="search" placeholder="Chercher une mesure" aria-label="Chercher une mesure" bind:value={q} />{/if}
        {#if detail?.mesures.length}<p class="tete"><span>{camps[0]}</span><span>{camps[1]}</span></p>{#each mesures.slice(0, q ? 60 : combien) as m, i (i)}<div class="m"><p><b class={{ plus: m.a > m.b }}>{nombre(m.a, 2)}</b><span>{m.nom.replaceAll('_', ' ')}</span><b class={{ plus: m.b > m.a }}>{nombre(m.b, 2)}</b></p><i><em style:width="{part(m)}%"></em></i></div>{:else}<p class="vide">Aucune mesure de ce nom.</p>{/each}
          {#if !q && mesures.length > combien}<button type="button" class="bt" onclick={() => (combien = 200)}>Voir les {mesures.length}</button>{/if}{/if}</Pli>
    </div>
    {#if sujet.lien || (regle && !etat.demo)}<p class="liens"><a class="bt" href={sujet.lien ?? `https://www.flashscore.fr/match/${encodeURIComponent(sujet.id)}`} target="_blank" rel="noopener noreferrer">Voir sur Flashscore</a></p>{/if}
  </div>{/key}
</Feuille>

<style>
  h2 { font-size: 27px; padding-right: 48px; letter-spacing: -0.025em; } .vs { font-size: 18px; color: var(--e2); } .gros { font-size: 62px; font-weight: 500; letter-spacing: -0.055em; line-height: 1.1; margin: 22px 0 4px; white-space: nowrap; } .avis { margin: 28px 0 24px; --fond-ici: #181b22; } .ou { color: var(--e2); margin-bottom: 24px; }
  table { width: 100%; border-collapse: collapse; } th, td { text-align: right; padding: 9px 0; } th { font-weight: 400; color: var(--e2); padding-left: 12px; } td:first-child { text-align: left; color: var(--e2); }
  .champ { width: 100%; margin-bottom: 12px; } .tete { display: flex; justify-content: space-between; color: var(--e2); } .m { padding: 10px 0; } .m p { display: flex; justify-content: space-between; gap: 12px; } .m span { color: var(--e2); } .m b { font-weight: 400; color: var(--e2); } .m .plus { color: var(--encre); font-weight: 600; } .m i { display: block; height: 5px; margin-top: 6px; border-radius: 9px; background: #2b2f37; overflow: hidden; } .m em { display: block; height: 100%; background: var(--e2); border-right: 3px solid #181b22; } .liens { margin-top: 26px; }
  @media (max-width: 700px) { .gros { font-size: 54px; } }
</style>
