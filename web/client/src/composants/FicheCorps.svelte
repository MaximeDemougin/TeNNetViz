<script>
  // Tout sur un pari ou un match : l'affiche, l'argent, l'avis du modele, puis
  // le passe du joueur, les cotes et les mesures, un onglet chacun.
  import { untrack } from 'svelte';
  import Avis from './Avis.svelte';
  import Onglets from './Onglets.svelte';
  import RangPari from './RangPari.svelte';
  import { fiche } from '../lib/api.js';
  import { sansAccents, synthese } from '../lib/calculs.js';
  import { argent, etat, precis, ramener } from '../lib/etat.svelte.js';
  import { cote, date, heure, instant, jourDe, nombre, pluriel, pourcent, quand, ton } from '../lib/format.js';
  import { enDirect, setsDuPari } from '../lib/paris.js';
  let { sujet } = $props();
  let detail = $state.raw(null), erreur = $state(''), q = $state(''), vue = $state('passe'), tous = $state(false);

  const regle = $derived('rang' in sujet), venir = $derived('a' in sujet && 'b' in sujet), t = $derived(regle ? sujet.t : instant(sujet.quand));
  const meilleur = $derived(venir ? ((sujet.a.marge ?? -99) >= (sujet.b.marge ?? -99) ? sujet.a : sujet.b) : null);
  const joueur = $derived(venir ? meilleur.nom : sujet.joueur), adverse = $derived(venir ? (meilleur === sujet.a ? sujet.b : sujet.a).nom : sujet.adverse);
  const prise = $derived(venir ? meilleur.prix : sujet.cote), juste = $derived(venir ? meilleur.juste : sujet.juste), marge = $derived(venir ? meilleur.marge : sujet.marge);
  const camps = $derived(venir ? [sujet.a.nom, sujet.b.nom] : sujet.match.split(' - ')), direct = $derived(!regle && !venir && sujet.commence ? enDirect(etat.direct, sujet) : null);
  const autres = $derived(etat.paris.filter((o) => o.joueur === joueur && o.rang !== sujet.rang)), bilan = $derived(synthese(autres)), S = $derived(regle ? setsDuPari(sujet) : null);
  const mesures = $derived((detail?.mesures ?? []).filter((m) => sansAccents(m.nom).includes(sansAccents(q)))), cotes = $derived([...(detail?.modele ?? []).map((l) => ['Modèle', l]), ...(detail?.marche ?? []).map((l) => ['Marché', l])]);
  const part = (m) => { const a = Math.abs(m.a ?? 0), b = Math.abs(m.b ?? 0); return a + b ? (a / (a + b)) * 100 : 50; };
  const mise = $derived(regle ? sujet.mise : ramener(sujet.mise, sujet.mise));
  // L'identite du match, pas l'objet : une relecture de minute ne ferme rien.
  const cle = $derived(`${sujet.id}|${joueur}|${sujet.rang ?? ''}`);
  $effect(() => { cle; const s = untrack(() => sujet); let ici = true; detail = null; erreur = ''; q = ''; tous = false; fiche(s).then((d) => ici && (detail = d)).catch((x) => ici && (erreur = x.message)); return () => { ici = false; }; });
</script>

<div class="corps {sujet.circuit}">
  <p class="ou"><i></i>{sujet.tournoi}<small>{[sujet.circuit, sujet.surface?.toLowerCase(), sujet.tour].filter(Boolean).join(', ')}<br />{regle ? `${date(jourDe(t))} à ${heure(t)}` : sujet.commence ? 'en cours' : quand(t, etat.maintenant)}</small></p>
  <div class="affiche"><div class="deuxl"><span class={['moi', { perdu: regle && sujet.gain < 0 }]}><b>{joueur}</b></span><span class={{ gagne: regle && sujet.gain < 0 }}><b>{adverse}</b></span></div>
    {#if S}<div class="sets2 tab">{#each [0, 1] as k (k)}<span>{#each S as x, i (i)}<b class={{ w: x[k] > x[1 - k] }}>{x[k]}</b>{/each}</span>{/each}</div>
    {:else if direct}<div class="sets2 tab">{#each direct.joueurs as j, i (i)}<span>{#each j.jeux as n, k (k)}<b class={{ w: k === j.jeux.length - 1 || +n > +direct.joueurs[1 - i].jeux[k] }}>{n}</b>{/each}<b class="pt">{j.point}</b></span>{/each}</div>
    {:else if venir}<div class="prix tab">{#each meilleur === sujet.a ? [sujet.a, sujet.b] : [sujet.b, sujet.a] as c, i (i)}<b class={{ fort: i === 0 }}>{cote(c.prix)}</b>{/each}</div>
    {:else if sujet.score}<small>{sujet.score}</small>{/if}</div>

  {#if regle}<p class="res {ton(sujet.gain)}"><b>{precis(sujet.gain)}</b><span>{sujet.gain > 0 ? 'gagnés' : sujet.gain < 0 ? 'perdus' : 'remboursé'}</span></p>
  {:else if venir}<p class="res {meilleur.ok ? 'v' : ''}"><b>{pourcent(marge)}</b><span>de marge{meilleur.exchange ? ', commission déduite' : ''}{sujet.parie ? '. Déjà parié' : meilleur.ok ? '' : '. Pas assez'}</span></p>
  {:else}<p class="res v"><b>{precis(ramener(sujet.possible, sujet.mise))}</b><span>à gagner</span></p>{/if}
  <div class="boites tab">{#if !venir}<div><small>Mise</small><b>{precis(mise, false)}</b></div>{/if}<div><small>Cote</small><b>{cote(prise)}</b></div><div><small>Prédiction</small><b>{cote(juste)}</b></div>{#if !venir}<div><small>Marge</small><b>{pourcent(marge)}</b></div>{/if}</div>
  <div class="avis"><Avis {juste} cote={prise} /></div>
</div>
<Onglets nom="Détail" options={[['passe', 'Son passé', autres.length], ['cotes', 'Cotes'], ['mesures', 'Mesures', detail?.mesures.length || undefined]]} valeur={vue} changer={(v) => (vue = v)} />
<div class="bas2">
  {#if vue === 'passe'}{#if autres.length}<p class="note haut">{pluriel(bilan.gagnes, 'gagné')} sur {bilan.paris}, <b class={ton(bilan.gain)}>{argent(bilan.gain)}</b> pour {argent(bilan.attendu)} attendus</p>{#each [...autres].reverse().slice(0, tous ? 200 : 5) as o (o.rang)}<RangPari {o} jour sujet={false} />{/each}{#if autres.length > 5 && !tous}<button type="button" class="bt" onclick={() => (tous = true)}>Voir les {autres.length}</button>{/if}{:else}<p class="note haut">Aucun autre pari sur ce joueur cette saison.</p>{/if}
  {:else if erreur}<p class="note haut">{erreur}</p>{:else if !detail}<p class="note haut">Lecture…</p>
  {:else if vue === 'cotes'}{#if cotes.length}<table><thead><tr><th></th><th>{camps[0]}</th><th>{camps[1]}</th></tr></thead><tbody>{#each cotes as [qui, l], i (i)}<tr><td>{qui}, {l.nom.toLowerCase()}</td><td>{cote(l.a)}</td><td>{cote(l.b)}</td></tr>{/each}</tbody></table>{:else}<p class="note haut">Aucune cote enregistrée pour ce match.</p>{/if}
  {:else if detail.mesures.length}{#if detail.mesures.length > 8}<input class="champ" type="search" placeholder="Chercher une mesure" aria-label="Chercher une mesure" bind:value={q} />{/if}<p class="tete"><span>{camps[0]}</span><span>{camps[1]}</span></p>
    {#each mesures.slice(0, 80) as m, i (i)}<div class="m tab"><p><b class={{ plus: m.a > m.b }}>{nombre(m.a, 2)}</b><span>{m.nom.replaceAll('_', ' ')}</span><b class={{ plus: m.b > m.a }}>{nombre(m.b, 2)}</b></p><i><em style:width="{part(m)}%"></em></i></div>{:else}<p class="note haut">Aucune mesure de ce nom.</p>{/each}
  {:else}<p class="note haut">Aucune mesure enregistrée pour ce match.</p>{/if}
  {#if sujet.lien || (regle && !etat.demo)}<a class="bt" href={sujet.lien ?? `https://www.flashscore.fr/match/${encodeURIComponent(sujet.id)}`} target="_blank" rel="noopener noreferrer">Voir sur Flashscore</a>{/if}
</div>

<style>
  .corps { display: grid; gap: 20px; padding: 24px var(--bord) 18px; } .ou { font-weight: 600; font-size: 17px; line-height: 1.45; } .ou i { display: inline-block; width: 9px; height: 9px; border-radius: 50%; background: var(--c); margin-right: 10px; vertical-align: 2px; } .ou small { display: block; font-weight: 400; padding-left: 19px; } .affiche { display: flex; align-items: center; justify-content: space-between; gap: 12px; font-size: 21px; } .affiche .deuxl { min-width: 0; gap: 3px; } .sets2 { gap: 3px; } .sets2 b { width: 26px; } .sets2 .pt { width: 36px; } .prix { display: grid; gap: 3px; text-align: right; } .prix b { font-weight: 400; color: var(--e2); } .prix .fort { color: var(--encre); font-weight: 600; }
  .res { display: flex; align-items: baseline; flex-wrap: wrap; gap: 0 11px; } .res b { font-size: 40px; font-weight: 700; letter-spacing: -0.03em; line-height: 1.1; } .res span { color: var(--e2); } .avis { --fond-ici: var(--carte); } .note { color: var(--e2); } .haut { padding: 4px 0 8px; }
  .bas2 { padding: 8px var(--bord) 24px; } table { width: 100%; border-collapse: collapse; } th { font-weight: 400; color: var(--e2); padding: 4px 0 6px 12px; } th, td { text-align: right; } td { padding: 9px 0; font-weight: 500; } td:first-child { text-align: left; color: var(--e2); font-weight: 400; }
  .champ { width: 100%; height: 42px; margin: 4px 0; } .tete { display: flex; justify-content: space-between; color: var(--e2); padding: 8px 0 0; } .m { padding: 8px 0; } .m p { display: flex; justify-content: space-between; gap: 12px; } .m span { color: var(--e2); } .m b { font-weight: 400; color: var(--e2); } .m .plus { color: var(--encre); font-weight: 600; } i { display: block; } .m i { height: 5px; margin-top: 6px; border-radius: 9px; background: var(--leve2); overflow: hidden; } em { display: block; height: 100%; background: var(--e3); border-right: 3px solid var(--carte); transition: background 0.2s; } .m:hover em { background: var(--encre); } .bt { margin-top: 14px; }
</style>
