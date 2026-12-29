<script>
  // Un pari ou un match : la carte, en grand. Le passe du joueur, les cotes et les
  // mesures restent fermes tant qu'on ne les demande pas.
  import Emo from './Emo.svelte';
  import { untrack } from 'svelte';
  import Avis from './Avis.svelte';
  import Duel from './Duel.svelte';
  import Icone from './Icone.svelte';
  import RangPari from './RangPari.svelte';
  import Recit from './Recit.svelte';
  import Terrain from './Terrain.svelte';
  import { fiche } from '../lib/api.js';
  import { sansAccents, synthese } from '../lib/calculs.js';
  import { argent, etat, precis, ramener } from '../lib/etat.svelte.js';
  import { cote, date, heure, instant, jourDe, nombre, pluriel, pourcent, quand, ton } from '../lib/format.js';
  import { ouvrir } from '../lib/mouvement.js';
  import { enDirect, setsDuPari } from '../lib/paris.js';
  let { sujet } = $props();
  let detail = $state.raw(null), erreur = $state(''), q = $state(''), vue = $state(''), tous = $state(false);

  const regle = $derived('rang' in sujet), venir = $derived('a' in sujet && 'b' in sujet), t = $derived(regle ? sujet.t : instant(sujet.quand));
  const meilleur = $derived(venir ? ((sujet.a.marge ?? -99) >= (sujet.b.marge ?? -99) ? sujet.a : sujet.b) : null);
  const joueur = $derived(venir ? meilleur.nom : sujet.joueur), adverse = $derived(venir ? (meilleur === sujet.a ? sujet.b : sujet.a).nom : sujet.adverse);
  const prise = $derived(venir ? meilleur.prix : sujet.cote), juste = $derived(venir ? meilleur.juste : sujet.juste), marge = $derived(venir ? meilleur.marge : sujet.marge);
  const camps = $derived(venir ? [sujet.a.nom, sujet.b.nom] : sujet.match.split(' - ')), direct = $derived(!regle && !venir && sujet.commence ? enDirect(etat.direct, sujet) : null);
  const autres = $derived(etat.paris.filter((o) => o.joueur === joueur && o.rang !== sujet.rang)), bilan = $derived(synthese(autres)), S = $derived(regle ? setsDuPari(sujet) : null);
  const mesures = $derived((detail?.mesures ?? []).filter((m) => sansAccents(m.nom).includes(sansAccents(q)))), cotes = $derived([...(detail?.modele ?? []).map((l) => ['Modèle', l]), ...(detail?.marche ?? []).map((l) => ['Marché', l])]);
  const part = (m) => { const a = Math.abs(m.a ?? 0), b = Math.abs(m.b ?? 0); return a + b ? (a / (a + b)) * 100 : 50; };
  // Ce que la base a garde du match : ses stats, ses points. Le premier nom n'est pas toujours le mien.
  const jeu = $derived(detail?.match), inverse = $derived(joueur !== camps[0]), duree = $derived(jeu?.minutes ? (jeu.minutes < 60 ? `${jeu.minutes}\u00a0min` : `${Math.floor(jeu.minutes / 60)}\u00a0h\u00a0${String(jeu.minutes % 60).padStart(2, '0')}`) : '');
  const mise = $derived(regle ? sujet.mise : ramener(sujet.mise, sujet.mise));
  // L'identite du match, pas l'objet : une relecture de minute ne ferme rien.
  const cle = $derived(`${sujet.id}|${joueur}|${sujet.rang ?? ''}`);
  $effect(() => { cle; const s = untrack(() => sujet); let ici = true; detail = null; erreur = ''; q = ''; tous = false; fiche(s).then((d) => ici && (detail = d)).catch((x) => ici && (erreur = x.message)); return () => { ici = false; }; });
</script>

<div class="corps {sujet.circuit}">
  <Terrain surface={sujet.surface}>
    <p class="ou"><Emo de={sujet.circuit} /><b>{sujet.tournoi}</b><span>{regle ? date(jourDe(t)) : sujet.commence ? 'en cours' : quand(t, etat.maintenant)}</span></p>
    <div class="affiche"><div class="deuxl"><span class={['moi', { perdu: regle && sujet.gain < 0 }]}><b>{joueur}</b></span><span class={{ gagne: regle && sujet.gain < 0 }}><b>{adverse}</b></span></div>
      {#if S}<div class="sets2 tab">{#each [0, 1] as k (k)}<span>{#each S as x, i (i)}<b class={{ w: x[k] > x[1 - k] }}>{x[k]}</b>{/each}</span>{/each}</div>
      {:else if direct}<div class="sets2 tab">{#each direct.joueurs as j, i (i)}<span>{#each j.jeux as n, k (k)}<b class={{ w: k === j.jeux.length - 1 || +n > +direct.joueurs[1 - i].jeux[k] }}>{n}</b>{/each}<b class="pt">{j.point}</b></span>{/each}</div>
      {:else if sujet.score}<small>{sujet.score}</small>{/if}</div>
    <p class="cadre2">{[sujet.tour, sujet.surface?.toLowerCase(), duree].filter(Boolean).join(', ')}</p>
  </Terrain>
  {#if regle}<p class="res {ton(sujet.gain)}"><span><Emo de={sujet.gain > 0 ? 'Gagné' : sujet.gain < 0 ? 'Perdu' : 'Remboursé'} />{sujet.gain > 0 ? 'Gagné' : sujet.gain < 0 ? 'Perdu' : 'Remboursé'}</span><b>{precis(sujet.gain)}</b></p>
  {:else if venir}<p class="res {meilleur.ok ? 'v' : ''}"><span>{sujet.parie ? 'Marge, déjà parié' : meilleur.ok ? 'Marge' : 'Marge trop faible'}</span><b>{pourcent(marge)}</b></p>
  {:else}<p class="res v"><span><Emo de="Gain potentiel" />Gain potentiel</span><b>{precis(ramener(sujet.possible, sujet.mise))}</b></p>{/if}
  <dl class="tab">{#if !venir}<div><dt>Mise</dt><dd class="a">{precis(mise, false)}</dd></div>{/if}<div><dt>Cote</dt><dd>{cote(prise)}</dd></div><div><dt>Prédiction</dt><dd>{cote(juste)}</dd></div>{#if !venir}<div><dt>Marge</dt><dd class={marge < 0 ? 'r' : 'b'}>{pourcent(marge)}</dd></div>{/if}</dl>
</div>
{#if jeu?.stats.length || jeu?.recit}<div class="jeu {sujet.circuit}">
  {#if jeu.stats.length}<h3><Emo de="Les mesures" />Le match</h3><Duel stats={jeu.stats} noms={[joueur, adverse]} {inverse} />{/if}
  {#if jeu.recit}<h3><Emo de="Mes paris" />Point par point</h3>{#key cle}<Recit recit={jeu.recit} noms={[joueur, adverse]} {inverse} />{/key}{/if}
</div>{/if}
<div class="suites">{#each [['passe', 'Ses autres paris', autres.length], ['cotes', 'Les cotes'], ['mesures', 'Les mesures']] as [k, nom, n] (k)}{#if k !== 'passe' || n}<section class={{ la: vue === k }}><button type="button" class="titre2" aria-expanded={vue === k} onclick={() => (vue = vue === k ? '' : k)}><Emo de={nom} />{nom}{#if n}<small>{n}</small>{/if}<Icone nom="bas" taille={16} trait={2} /></button>
  {#if vue === k}<div transition:ouvrir><div class="dedans2">
    {#if k === 'passe'}<p class="note">{pluriel(bilan.gagnes, 'gagné')} sur {bilan.paris}, <b class={ton(bilan.gain)}>{argent(bilan.gain)}</b></p>{#each [...autres].reverse().slice(0, tous ? 200 : 5) as o (o.rang)}<RangPari {o} jour sujet={false} />{/each}{#if autres.length > 5 && !tous}<button type="button" class="bt" onclick={() => (tous = true)}>Voir les {autres.length}</button>{/if}
    {:else if erreur}<p class="note">{erreur}</p>{:else if !detail}<p class="note">Lecture…</p>
    {:else if k === 'cotes'}<div class="avis"><Avis {juste} cote={prise} /></div>{#if cotes.length}<table><thead><tr><th></th><th>{camps[0]}</th><th>{camps[1]}</th></tr></thead><tbody>{#each cotes as [qui, l], i (i)}<tr><td>{qui}, {l.nom.toLowerCase()}</td><td>{cote(l.a)}</td><td>{cote(l.b)}</td></tr>{/each}</tbody></table>{:else}<p class="note">Aucune autre cote enregistrée.</p>{/if}
    {:else if detail.mesures.length}{#if detail.mesures.length > 8}<input class="champ" type="search" placeholder="Chercher une mesure" aria-label="Chercher une mesure" bind:value={q} />{/if}<p class="tete"><span>{camps[0]}</span><span>{camps[1]}</span></p>
      {#each mesures.slice(0, 80) as m, i (i)}<div class="m tab"><p><b class={{ plus: m.a > m.b }}>{nombre(m.a, 2)}</b><span>{m.nom.replaceAll('_', ' ')}</span><b class={{ plus: m.b > m.a }}>{nombre(m.b, 2)}</b></p><i><em style:width="{part(m)}%"></em></i></div>{:else}<p class="note">Aucune mesure de ce nom.</p>{/each}
    {:else}<p class="note">Aucune mesure enregistrée pour ce match.</p>{/if}</div></div>{/if}</section>{/if}{/each}
  {#if sujet.lien || (regle && !etat.demo)}<a class="titre2" href={sujet.lien ?? `https://www.flashscore.fr/match/${encodeURIComponent(sujet.id)}`} target="_blank" rel="noopener noreferrer">Flashscore<Icone nom="droite" taille={16} trait={2} /></a>{/if}</div>

<style>
  .corps { display: grid; gap: 14px; padding: 20px 20px 20px; } .ou { display: flex; align-items: center; gap: 10px; white-space: nowrap; } .ou b { font-weight: 500; overflow: hidden; text-overflow: ellipsis; } .ou span { color: var(--encre); opacity: 0.86; margin-left: auto; }
  .affiche { display: flex; align-items: center; justify-content: space-between; gap: 12px; font-size: 24px; letter-spacing: -0.01em; } .affiche .deuxl { min-width: 0; gap: 2px; } .affiche .moi::after { display: none; } .sets2 { gap: 2px; } .sets2 b { width: 30px; } .sets2 .pt { width: 42px; }
  .res { display: grid; justify-items: center; gap: 2px; padding: 16px 12px 18px; border-radius: 14px; background: var(--voile1); } .res.v, .res.r { background: color-mix(in srgb, currentColor 14%, transparent); } .res span { color: var(--e2); } .res b { font-size: 40px; font-weight: 700; letter-spacing: -0.03em; line-height: 1.1; }
  dl { display: grid; grid-template-columns: repeat(auto-fit, minmax(76px, 1fr)); gap: 8px; } dl div { display: grid; gap: 3px; padding: 11px 6px 12px; border-radius: 14px; background: var(--voile1); text-align: center; } dt { color: var(--e2); font-size: 15px; } dd { font-weight: 700; font-size: 17px; white-space: nowrap; }
  .jeu { padding: 6px var(--bord) 26px; } h3 { display: flex; align-items: center; gap: 9px; font-size: 17px; font-weight: 600; margin: 18px 0 16px; } .jeu > h3:not(:first-child) { margin-top: 34px; } .cadre2 { color: var(--encre); opacity: 0.86; font-size: 15px; }
  .suites { padding: 0 12px 16px; } section, .suites > a { border-top: 1px solid var(--voile1); } .titre2 { display: flex; align-items: center; gap: 9px; width: 100%; min-height: 54px; padding: 0 14px; border-radius: 14px; text-decoration: none; transition: background 0.2s; } .titre2:hover { background: var(--choix); } .titre2 :global(svg) { margin-left: auto; color: var(--e3); transition: rotate 0.3s var(--souple); } .la .titre2 :global(svg) { rotate: 180deg; } .dedans2 { padding: 2px 14px 18px; } .note { color: var(--e2); padding-bottom: 8px; } .avis { --fond-ici: var(--carte); padding: 4px 0 14px; }
  table { width: 100%; border-collapse: collapse; } th { font-weight: 400; color: var(--e2); padding: 4px 0 6px 12px; } th, td { text-align: right; } td { padding: 9px 0; font-weight: 500; } td:first-child { text-align: left; color: var(--e2); font-weight: 400; }
  .champ { width: 100%; height: 42px; margin: 4px 0; } .tete { display: flex; justify-content: space-between; color: var(--e2); padding: 8px 0 0; } .m { padding: 8px 0; } .m p { display: flex; justify-content: space-between; gap: 12px; } .m span { color: var(--e2); } .m b { font-weight: 400; color: var(--e2); } .m .plus { color: var(--encre); font-weight: 600; } .m i { display: block; height: 5px; margin-top: 6px; border-radius: 9px; background: var(--leve2); overflow: hidden; } em { display: block; height: 100%; background: var(--e3); border-right: 3px solid var(--carte); transition: background 0.2s; } .m:hover em { background: var(--encre); } .bt { margin-top: 14px; }
</style>
