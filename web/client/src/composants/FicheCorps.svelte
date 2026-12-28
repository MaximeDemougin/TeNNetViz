<script>
  // Tout sur un pari ou un match : l'affiche, l'argent, l'avis du modele, puis
  // le passe du joueur, les cotes et les mesures, un onglet chacun.
  import { untrack } from 'svelte';
  import Avis from './Avis.svelte';
  import Onglets from './Onglets.svelte';
  import RangPari from './RangPari.svelte';
  import Tournoi from './Tournoi.svelte';
  import { fiche } from '../lib/api.js';
  import { sansAccents, synthese } from '../lib/calculs.js';
  import { argent, etat, precis, ramener } from '../lib/etat.svelte.js';
  import { cote, date, heure, instant, jourDe, nombre, pluriel, pourcent, quand, ton } from '../lib/format.js';
  import { enDirect, setsDuPari } from '../lib/paris.js';
  let { sujet } = $props();
  let detail = $state.raw(null), erreur = $state(''), q = $state(''), vue = $state('passe');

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
  $effect(() => { cle; const s = untrack(() => sujet); let ici = true; detail = null; erreur = ''; q = ''; fiche(s).then((d) => ici && (detail = d)).catch((x) => ici && (erreur = x.message)); return () => { ici = false; }; });
</script>

<div class="corps {sujet.circuit}">
  <Tournoi nom={sujet.tournoi} circuit={sujet.circuit} surface={sujet.surface} suite={sujet.tour}><span class="qd">{regle ? date(jourDe(t)) : ''}<br />{regle ? heure(t) : quand(t, etat.maintenant)}</span></Tournoi>
  <div class="affiche"><div class="deuxl"><span class={['moi', { perdu: regle && sujet.gain < 0 }]}><b>{joueur}</b></span><span class={{ gagne: regle && sujet.gain < 0 }}><b>{adverse}</b></span></div>
    {#if S}<div class="sets2 tab">{#each [0, 1] as k (k)}<span>{#each S as x, i (i)}<b class={{ w: x[k] > x[1 - k] }}>{x[k]}</b>{/each}</span>{/each}</div>
    {:else if direct}<div class="sets2 tab">{#each direct.joueurs as j, i (i)}<span>{#each j.jeux as n, k (k)}<b class={{ w: k === j.jeux.length - 1 || +n > +direct.joueurs[1 - i].jeux[k] }}>{n}</b>{/each}<b class="pt">{j.point}</b></span>{/each}</div>
    {:else if venir}<div class="pile prix tab">{#each meilleur === sujet.a ? [sujet.a, sujet.b] : [sujet.b, sujet.a] as c, i (i)}<b class={{ fort: i === 0 }}>{cote(c.prix)}</b>{/each}</div>
    {:else if sujet.score}<small>{sujet.score}</small>{/if}</div>

  {#if regle}<p class="res {sujet.gain > 0 ? 'bon' : sujet.gain < 0 ? 'mal' : ''}"><span>{sujet.gain > 0 ? 'Gagné' : sujet.gain < 0 ? 'Perdu' : 'Remboursé'}</span><b>{precis(sujet.gain)}</b></p>
  {:else if venir}<p class="res {meilleur.ok ? 'bon' : ''}"><span>{meilleur.ok ? (sujet.parie ? 'Déjà parié' : 'Opportunité') : 'Pas d’opportunité'}</span><b>{pourcent(marge)}</b></p>
  {:else}<p class="res bon"><span>Gain potentiel</span><b>{precis(ramener(sujet.possible, sujet.mise))}</b></p>{/if}
  <div class="boites tab">{#if venir}<div><small>Prédiction</small><b>{cote(juste)}</b></div>{:else}<div><small>Mise</small><b class="a">{precis(mise, false)}</b></div>{/if}<div><small>Cote</small><b>{cote(prise)}</b></div>{#if !venir}<div><small>Prédiction</small><b>{cote(juste)}</b></div>{/if}<div><small>Marge</small><b class="bleu">{pourcent(marge)}</b></div>{#if venir}<div><small>Chances</small><b>{juste ? `${nombre(100 / juste)} %` : '—'}</b></div>{/if}</div>
  <div class="avis"><Avis {juste} cote={prise} /></div>
  {#if venir && meilleur.exchange}<p class="note">Marge nette de la commission OrbitX.</p>{/if}
</div>
<Onglets nom="Détail" options={[['passe', 'Son passé', autres.length], ['cotes', 'Cotes'], ['mesures', 'Mesures', detail?.mesures.length || undefined]]} valeur={vue} changer={(v) => (vue = v)} />
<div class="bas2">
  {#if vue === 'passe'}{#if autres.length}<p class="note haut">{pluriel(bilan.gagnes, 'gagné')} sur {bilan.paris}, <b class={ton(bilan.gain)}>{argent(bilan.gain)}</b> pour {argent(bilan.attendu)} attendus</p>{#each [...autres].reverse().slice(0, 12) as o (o.rang)}<RangPari {o} jour sujet={false} />{/each}{:else}<p class="note haut">Aucun autre pari sur ce joueur cette saison.</p>{/if}
  {:else if erreur}<p class="note haut">{erreur}</p>{:else if !detail}<p class="note haut">Lecture…</p>
  {:else if vue === 'cotes'}{#if cotes.length}<table><thead><tr><th></th><th>{camps[0]}</th><th>{camps[1]}</th></tr></thead><tbody>{#each cotes as [qui, l], i (i)}<tr><td>{qui}, {l.nom.toLowerCase()}</td><td>{cote(l.a)}</td><td>{cote(l.b)}</td></tr>{/each}</tbody></table>{:else}<p class="note haut">Aucune cote enregistrée pour ce match.</p>{/if}
  {:else if detail.mesures.length}{#if detail.mesures.length > 8}<input class="champ" type="search" placeholder="Chercher une mesure" aria-label="Chercher une mesure" bind:value={q} />{/if}<p class="tete"><span>{camps[0]}</span><span>{camps[1]}</span></p>
    {#each mesures.slice(0, 80) as m, i (i)}<div class="m tab"><p><b class={{ plus: m.a > m.b }}>{nombre(m.a, 2)}</b><span>{m.nom.replaceAll('_', ' ')}</span><b class={{ plus: m.b > m.a }}>{nombre(m.b, 2)}</b></p><i><em style:width="{part(m)}%"></em></i></div>{:else}<p class="note haut">Aucune mesure de ce nom.</p>{/each}
  {:else}<p class="note haut">Aucune mesure enregistrée pour ce match.</p>{/if}
  {#if sujet.lien || (regle && !etat.demo)}<a class="bt" href={sujet.lien ?? `https://www.flashscore.fr/match/${encodeURIComponent(sujet.id)}`} target="_blank" rel="noopener noreferrer">Voir sur Flashscore</a>{/if}
</div>

<style>
  .corps { display: grid; gap: 12px; padding: 5px 0 14px; } .corps > :not(:first-child) { margin-inline: 18px; } .qd { font-size: 13px; color: var(--e2); text-align: right; line-height: 1.35; } .affiche { display: flex; align-items: center; justify-content: space-between; gap: 12px; font-size: 18px; } .affiche .deuxl { min-width: 0; } .sets2 b { width: 23px; } .sets2 .pt { width: 32px; } .prix { text-align: right; } .prix b { font-weight: 500; color: var(--e2); } .prix .fort { color: var(--encre); font-weight: 700; }
  .res { display: flex; align-items: center; justify-content: space-between; border-radius: 12px; padding: 10px 14px; background: var(--leve); font-weight: 600; } .res b { font-size: 23px; font-weight: 800; letter-spacing: -0.01em; } .bon { background: rgb(46 189 150 / 0.14); } .bon b { color: var(--vert); } .mal { background: rgb(240 96 95 / 0.13); } .mal b { color: var(--rouge); } .bleu { color: var(--bleu); } .avis { --fond-ici: var(--carte); padding-top: 2px; } .note { color: var(--e2); font-size: 14px; } .haut { padding: 12px 0 6px; }
  .bas2 { padding: 0 18px 18px; } .bas2 :global(.rang) { font-size: 15px; min-height: 52px; } table { width: 100%; border-collapse: collapse; margin-top: 4px; } th { font-size: 13px; font-weight: 600; color: var(--e2); padding: 8px 0 4px 12px; } th, td { text-align: right; } td { padding: 9px 0; border-top: 1px solid #20242d; font-weight: 600; } td:first-child { text-align: left; color: var(--e2); font-weight: 500; }
  .champ { width: 100%; height: 40px; margin: 12px 0 4px; } .tete { display: flex; justify-content: space-between; color: var(--e2); padding: 8px 0 0; font-size: 14px; } .m { padding: 7px 0; } .m p { display: flex; justify-content: space-between; gap: 12px; } .m span { color: var(--e2); } .m b { font-weight: 500; color: var(--e2); } .m .plus { color: var(--encre); font-weight: 700; } i { display: block; height: 5px; margin-top: 5px; border-radius: 9px; background: var(--leve2); overflow: hidden; } em { display: block; height: 100%; background: var(--e2); border-right: 3px solid var(--carte); } .bt { margin-top: 16px; }
</style>
