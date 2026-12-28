<script>
  // Un match en cours, en detail : le score, la position du compte, les cotes.
  import Feuille from './Feuille.svelte';
  import Graphe from './Graphe.svelte';
  import Pli from './Pli.svelte';
  import { directMatch } from '../lib/api.js';
  import { etat } from '../lib/etat.svelte.js';
  import { cote, heure, instant, nombre, pluriel, pourcent, ton } from '../lib/format.js';
  let { match, fermer } = $props();
  let d = $state.raw(null), erreur = $state(''), lay = $state(false);
  const noms = $derived(match.joueurs.map((j) => j.nom)), court = (n) => n.split(' ')[0], euros = (v, s = true) => `${nombre(v, 2, s)}\u00a0€`, A = '#6fa8fc', B = '#f387bd';
  $effect(() => { match; directMatch(match.event_ids).then((r) => { d = r; erreur = ''; }).catch((x) => (erreur = x.message)); });
  const courbe = (k) => (d?.serie ?? []).filter((r) => r[k] > 1).map((r) => [instant(r.t), r[k]]);
  const S = $derived([{ nom: 'back a', points: courbe('back_odds_a'), couleur: A, escalier: true }, { nom: 'back b', points: courbe('back_odds_b'), couleur: B, escalier: true }, ...(lay ? [{ nom: 'lay a', points: courbe('lay_odds_a'), couleur: A, tirets: '3 4', large: 1.2, escalier: true }, { nom: 'lay b', points: courbe('lay_odds_b'), couleur: B, tirets: '3 4', large: 1.2, escalier: true }] : [])].filter((s) => s.points.length > 1));
  const temps = $derived.by(() => { const t = S.flatMap((s) => s.points.map((p) => p[0])); if (!t.length) return []; const a = Math.min(...t), b = Math.max(...t), pas = [5, 10, 15, 30, 60].map((m) => m * 6e4).find((p) => (b - a) / p < 6) ?? 36e5, out = []; for (let x = Math.ceil(a / pas) * pas; x <= b; x += pas) out.push([x, heure(x)]); return out; });
  const lire = (x) => { const s = d.serie, r = s.reduce((m, q) => (Math.abs(instant(q.t) - x) < Math.abs(instant(m.t) - x) ? q : m)); return { x: instant(r.t), texte: `${heure(instant(r.t))} ${r.score ?? ''} ${r.points ?? ''} : ${cote(r.back_odds_a)} et ${cote(r.back_odds_b)}` }; };
  const miens = $derived(Object.entries(d?.positions ?? {})), sortie = $derived(miens.some(([, p]) => p.cash_out !== null) ? miens.reduce((a, [, p]) => a + (p.cash_out ?? 0), 0) : null);
  const breaks = $derived((d?.jeux ?? []).filter((j) => j.break).length);
</script>

<Feuille nom="{noms[0]} contre {noms[1]}, en direct" haut={match.event_id} {fermer}>
  <p class="discret tour">{match.competition}, {match.tournoi}</p>
  <div class="score">{#each match.joueurs as j, i (i)}<h2><i class={{ sert: j.sert }}></i>{j.nom}</h2><p>{#each j.jeux as n, k (k)}<b class={{ dernier: k === j.jeux.length - 1 }}>{n}</b>{/each}<b class="pt">{j.point}</b></p>{/each}</div>
  {#if erreur}<p class="vide" role="alert">{erreur}</p>{:else if !d}<p class="vide">Lecture…</p>{:else}
    {#if d.chance_a !== null}<div class="chance" role="img" aria-label="Le marché donne {nombre(d.chance_a * 100)} % à {noms[0]}"><p><span>{nombre(d.chance_a * 100)} % {court(noms[0])}</span><span>{court(noms[1])} {nombre(100 - d.chance_a * 100)} %</span></p><i><em style:width="{d.chance_a * 100}%"></em></i></div>{/if}
    {#if miens.length && !etat.unites}<p class="discret">En sortant maintenant, à peu près</p><p class="sortir {ton(sortie)}">{sortie === null ? '—' : euros(sortie)}</p>{/if}
    {#if d.non_rattaches && !etat.unites}<p class="discret">{pluriel(d.non_rattaches, 'pari')} sur ce match sans joueur reconnu.</p>{/if}
    {#if S.length}<Graphe nom="Cotes pendant le match" hauteur={220} log ecrireY={(v) => nombre(v, v < 2 ? 2 : v < 10 ? 1 : 0)} reperesY={[1.01, 1.1, 1.25, 1.5, 2, 3, 5, 10, 20, 50, 100, 300, 1000]} series={S} reperesX={temps} {lire} /><p class="leg"><span style:--t={A}>{court(noms[0])}</span><span style:--t={B}>{court(noms[1])}</span><button type="button" class="doux" aria-pressed={lay} onclick={() => (lay = !lay)}>{lay ? 'Masquer le lay' : 'Montrer le lay'}</button></p>{:else}<p class="vide">Ce match n’a pas de marché apparié : score seul.</p>{/if}
    <div class="plis">
      {#if miens.length && !etat.unites}<Pli titre={miens.length > 1 ? `Tes ${miens.length} paris` : 'Ton pari'} aide="{euros(miens.reduce((a, [, p]) => a + p.mise, 0), false)} en risque">{#each miens as [c, p] (c)}{@render position(c, p)}{/each}<p class="phrase">Le prix de sortie suit la meilleure cote affichée, commission déduite. OrbitX applique son propre écart.</p></Pli>{/if}
      {#if d.jeux.length}<Pli titre="Jeu par jeu" aide="{pluriel(d.jeux.length, 'jeu', 'jeux')}, {pluriel(breaks, 'break')}"><p class="phrase">Chaque case est le jeu de service d’un joueur, pleine s’il l’a perdu.</p><div class="jeux" style:--n={d.jeux.length}>{#each [0, 1] as s (s)}<span>{court(noms[s])}</span>{#each d.jeux as j, i (i)}<i class={{ servi: j.serveur === s, brise: j.serveur === s && j.break }} title={j.serveur === s ? `Jeu ${j.jeu ?? i + 1} : ${j.break ? 'break' : 'service tenu'}` : undefined}></i>{/each}{/each}</div></Pli>{/if}
      {#if d.statistiques.length}<Pli titre="Statistiques" aide="Aces, services, points"><table><tbody>{#each d.statistiques as s, i (i)}<tr><td class={{ plus: s.a > s.b }}>{nombre(s.a)}</td><th>{s.nom}</th><td class={{ plus: s.b > s.a }}>{nombre(s.b)}</td></tr>{/each}</tbody></table></Pli>{/if}
    </div>
  {/if}
</Feuille>

{#snippet position(c, p)}
  <article><p>{p.sens === 'lay' ? 'Contre' : 'Pour'} <b>{noms[c === 'a' ? 0 : 1]}</b>{p.sens === 'lay' ? `, donc sur ${noms[c === 'a' ? 1 : 0]}` : ''}</p>
    <dl class="faits"><div><dt>Sortir</dt><dd class={ton(p.cash_out)}>{p.cash_out === null ? '—' : euros(p.cash_out)}</dd></div><div><dt>Risque</dt><dd>{euros(p.mise, false)}</dd></div><div><dt>Si gagné</dt><dd>{euros(p.gain)}</dd></div><div><dt>Valeur</dt><dd class={ton(p.valeur)}>{p.valeur === null ? '—' : pourcent(p.valeur * 100)}</dd></div><div><dt>Cote obtenue</dt><dd>{cote(p.cote_equivalente)}</dd></div><div><dt>Cote du modèle</dt><dd>{cote(p.cote_modele)}</dd></div></dl></article>
{/snippet}

<style>
  .tour { padding-right: 48px; } .score { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 6px 14px; align-items: center; margin: 20px 0 26px; } h2 { font-size: 22px; display: flex; align-items: center; gap: 10px; } h2 i { width: 8px; height: 8px; border-radius: 50%; flex: none; } h2 .sert { background: #d9f24b; } .score p { display: flex; } .score b { width: 27px; text-align: center; font-size: 22px; font-weight: 400; color: var(--e2); } .score .dernier { color: var(--encre); font-weight: 600; } .score .pt { width: 40px; color: var(--vert); font-weight: 600; }
  .chance { margin-bottom: 28px; } .chance p { display: flex; justify-content: space-between; } .chance i { display: block; height: 10px; border-radius: 9px; overflow: hidden; background: #f387bd; margin-top: 8px; } .chance em { display: block; height: 100%; background: #6fa8fc; border-right: 3px solid #15171b; transition: width 0.8s var(--souple); }
  article { margin-bottom: 26px; } .sortir { margin-bottom: 24px; font-size: 50px; font-weight: 500; letter-spacing: -0.05em; line-height: 1.25; white-space: nowrap; } .faits { margin-top: 12px; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; } .faits dd { font-size: 18px; } .faits dt { font-size: 14.500px; }
  .leg { display: flex; align-items: center; gap: 20px; color: var(--e2); min-height: 44px; } .leg span::before { content: ''; display: inline-block; width: 16px; border-top: 2px solid var(--t); vertical-align: 5px; margin-right: 8px; } .leg button { margin-left: auto; min-height: 44px; } .plis { margin-top: 18px; }
  .jeux { display: grid; grid-template-columns: minmax(70px, auto) repeat(var(--n), minmax(4px, 1fr)); gap: 5px 3px; align-items: center; margin-top: 14px; } .jeux span { color: var(--e2); padding-right: 8px; } .jeux i { height: 20px; border-radius: 5px; } .servi { background: #2b2f37; } .jeux .brise { background: var(--rouge); } table { width: 100%; border-collapse: collapse; } td, th { padding: 9px 0; } th { font-weight: 400; color: var(--e2); } td { width: 60px; } td:last-child { text-align: right; } .plus { font-weight: 600; }
</style>
