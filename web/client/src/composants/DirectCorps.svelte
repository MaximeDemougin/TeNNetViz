<script>
  // Un match en cours, en detail : le score, les chances, les cotes, tes paris.
  import Graphe from './Graphe.svelte';
  import Onglets from './Onglets.svelte';
  import Tournoi from './Tournoi.svelte';
  import { directMatch } from '../lib/api.js';
  import { etat } from '../lib/etat.svelte.js';
  import { cote, heure, instant, nombre, pluriel, pourcent, ton } from '../lib/format.js';
  let { match } = $props();
  let d = $state.raw(null), erreur = $state(''), lay = $state(false), vue = $state('cotes');
  const noms = $derived(match.joueurs.map((j) => j.nom)), court = (n) => n.split(' ')[0], euros = (v, s = true) => (v === null || v === undefined ? '—' : `${nombre(v, 2, s)}\u00a0€`), A = '#5b9bfa', B = '#ec5fa5', ids = $derived(match.event_ids);
  const circuit = $derived(/double/i.test(match.competition) ? 'Doubles' : /wta/i.test(match.competition) ? 'WTA' : 'ATP');
  $effect(() => { ids; d = null; }); // un autre match : on ne montre pas les cotes du precedent
  $effect(() => { const voulu = ids; match; directMatch(voulu).then((r) => { if (voulu === ids) { d = r; erreur = ''; } }).catch((x) => { if (voulu === ids) erreur = x.message; }); });
  const courbe = (k) => (d?.serie ?? []).filter((r) => r[k] > 1).map((r) => [instant(r.t), r[k]]);
  const S = $derived([{ nom: 'back a', points: courbe('back_odds_a'), couleur: A, escalier: true }, { nom: 'back b', points: courbe('back_odds_b'), couleur: B, escalier: true }, ...(lay ? [{ nom: 'lay a', points: courbe('lay_odds_a'), couleur: A, tirets: '3 4', large: 1.2, escalier: true }, { nom: 'lay b', points: courbe('lay_odds_b'), couleur: B, tirets: '3 4', large: 1.2, escalier: true }] : [])].filter((s) => s.points.length > 1));
  const temps = $derived.by(() => { const t = S.flatMap((s) => s.points.map((p) => p[0])); if (!t.length) return []; const a = Math.min(...t), b = Math.max(...t), pas = [5, 10, 15, 30, 60].map((m) => m * 6e4).find((p) => (b - a) / p < 6) ?? 36e5, out = []; for (let x = Math.ceil(a / pas) * pas; x <= b; x += pas) out.push([x, heure(x)]); return out; });
  const lire = (x) => { const r = d.serie.reduce((m, q) => (Math.abs(instant(q.t) - x) < Math.abs(instant(m.t) - x) ? q : m)); return { x: instant(r.t), texte: `${heure(instant(r.t))} ${r.score ?? ''} ${r.points ?? ''} : ${cote(r.back_odds_a)} et ${cote(r.back_odds_b)}` }; };
  const breaks = $derived((d?.jeux ?? []).filter((j) => j.break).length), miens = $derived(etat.unites ? [] : Object.entries(d?.positions ?? {})), sortie = $derived(miens.some(([, p]) => p.cash_out !== null) ? miens.reduce((a, [, p]) => a + (p.cash_out ?? 0), 0) : null);
</script>

<div class="corps {circuit}">
  <Tournoi nom={match.tournoi} circuit={match.competition}><span class="hr">{match.debut ? heure(instant(match.debut)) : ''}</span></Tournoi>
  <div class="affiche"><div class="deuxl">{#each match.joueurs as j, i (i)}<span class="gagne"><i class={{ sert: j.sert }}></i><b>{j.nom}</b></span>{/each}</div><div class="sets2 tab">{#each match.joueurs as j, i (i)}<span>{#each j.jeux as n, k (k)}<b class={{ w: k === j.jeux.length - 1 || +n > +match.joueurs[1 - i].jeux[k] }}>{n}</b>{/each}<b class="pt">{j.point}</b></span>{/each}</div></div>
  {#if erreur}<p class="note" role="alert">{erreur}</p>{:else if !d}<p class="note">Lecture…</p>{:else}
    {#if d.chance_a !== null}<div class="chance" role="img" aria-label="Le marché donne {nombre(d.chance_a * 100)} % à {noms[0]}"><p><b>{nombre(d.chance_a * 100)} %</b><span>chances selon le marché</span><b>{nombre(100 - d.chance_a * 100)} %</b></p><i><em style:width="{d.chance_a * 100}%"></em></i></div>{/if}
    {#if miens.length}<p class="res {sortie === null ? '' : sortie >= 0 ? 'bon' : 'mal'}"><span>En sortant maintenant</span><b>{euros(sortie)}</b></p>{/if}{/if}
</div>
{#if d}
  <Onglets nom="Détail du match" options={[['cotes', 'Cotes'], ...(miens.length ? [['paris', 'Tes paris', miens.length]] : []), ...(d.jeux.length ? [['jeux', 'Jeux']] : []), ...(d.statistiques.length ? [['stats', 'Stats']] : [])]} valeur={vue} changer={(v) => (vue = v)} />
  <div class="bas2">
    {#if vue === 'paris' && miens.length}{#each miens as [c, p] (c)}<p class="titre">{p.sens === 'lay' ? 'Contre' : 'Pour'} <b>{noms[c === 'a' ? 0 : 1]}</b>{p.sens === 'lay' ? `, donc sur ${noms[c === 'a' ? 1 : 0]}` : ''}</p>
      <div class="boites trois tab"><div><small>Risque</small><b class="a">{euros(p.mise, false)}</b></div><div><small>Si gagné</small><b class="v">{euros(p.gain)}</b></div><div><small>Sortie</small><b class={ton(p.cash_out)}>{euros(p.cash_out)}</b></div><div><small>Cote obtenue</small><b>{cote(p.cote_equivalente)}</b></div><div><small>Prédiction</small><b>{cote(p.cote_modele)}</b></div><div><small>Valeur</small><b class={ton(p.valeur)}>{p.valeur === null ? '—' : pourcent(p.valeur * 100)}</b></div></div>{/each}<p class="note">La sortie suit la meilleure cote affichée, commission déduite. OrbitX applique son propre écart.</p>
    {:else if vue === 'jeux'}<p class="note">{pluriel(d.jeux.length, 'jeu', 'jeux')}, {pluriel(breaks, 'break')}. Une case par jeu de service, rouge s’il est perdu.</p><div class="jeux" style:--n={d.jeux.length}>{#each [0, 1] as s (s)}<span>{court(noms[s])}</span>{#each d.jeux as j, i (i)}<i class={{ servi: j.serveur === s, brise: j.serveur === s && j.break }}></i>{/each}{/each}</div>
    {:else if vue === 'stats'}{#each d.statistiques as s, i (i)}<div class="st"><p><b>{nombre(s.a)}</b><span>{s.nom}</span><b>{nombre(s.b)}</b></p><i><em style:width="{(s.a ?? 0) + (s.b ?? 0) ? ((s.a ?? 0) / ((s.a ?? 0) + (s.b ?? 0))) * 100 : 50}%"></em></i></div>{/each}
    {:else if S.length}<div class="gr"><Graphe nom="Cotes pendant le match" hauteur={210} log ecrireY={(v) => nombre(v, v < 2 ? 2 : v < 10 ? 1 : 0)} reperesY={[1.01, 1.1, 1.25, 1.5, 2, 3, 5, 10, 20, 50, 100, 300, 1000]} series={S} reperesX={temps} {lire} /></div><p class="leg"><span style:--t={A}>{court(noms[0])}</span><span style:--t={B}>{court(noms[1])}</span><button type="button" class="pp voir" aria-pressed={lay} onclick={() => (lay = !lay)}>Lay</button></p>
    {:else}<p class="note">Ce match n’a pas de marché apparié : score seul.</p>{/if}
    {#if d.non_rattaches && !etat.unites}<p class="note">{pluriel(d.non_rattaches, 'pari')} sur ce match sans joueur reconnu.</p>{/if}
  </div>
{/if}

<style>
  .corps { display: grid; gap: 13px; padding: 5px 0 14px; } .corps > :not(:first-child) { margin-inline: 18px; } .hr { color: var(--e2); font-size: 14px; } .affiche { display: flex; align-items: center; justify-content: space-between; gap: 12px; font-size: 18px; } .affiche i { width: 8px; height: 8px; border-radius: 50%; flex: none; } .affiche .sert { background: #d9f24b; } .sets2 b { width: 23px; } .sets2 .pt { width: 34px; } .note { color: var(--e2); font-size: 14px; }
  .chance p { display: flex; justify-content: space-between; } .chance span { color: var(--e2); font-size: 14px; } .chance i, .st i { display: block; height: 7px; border-radius: 9px; overflow: hidden; background: #ec5fa5; margin-top: 6px; } .chance em, .st em { display: block; height: 100%; background: #5b9bfa; border-right: 3px solid var(--carte); transition: width 0.8s var(--souple); }
  .res { display: flex; align-items: center; justify-content: space-between; border-radius: 12px; padding: 10px 14px; background: var(--leve); font-weight: 600; } .res b { font-size: 23px; font-weight: 800; } .bon { background: rgb(46 189 150 / 0.14); } .bon b { color: var(--vert); } .mal { background: rgb(240 96 95 / 0.13); } .mal b { color: var(--rouge); }
  .bas2 { padding: 14px 18px 18px; display: grid; gap: 12px; } .gr { margin-left: -14px; } .leg { display: flex; align-items: center; gap: 18px; color: var(--e2); } .leg span::before { content: ''; display: inline-block; width: 16px; border-top: 2px solid var(--t); vertical-align: 5px; margin-right: 8px; } .leg button { margin-left: auto; } .trois { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .jeux { display: grid; grid-template-columns: minmax(64px, auto) repeat(var(--n), minmax(3px, 1fr)); gap: 5px 2px; align-items: center; } .jeux span { color: var(--e2); padding-right: 8px; } .jeux i { height: 20px; border-radius: 4px; } .servi { background: var(--leve2); } .jeux .brise { background: var(--rouge); } .st p { display: flex; justify-content: space-between; } .st span { color: var(--e2); }
</style>
