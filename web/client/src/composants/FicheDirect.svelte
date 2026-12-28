<script>
  // Un match en cours, en detail : la position du compte, les cotes, les jeux.
  import Graphe from './Graphe.svelte';
  import Icone from './Icone.svelte';
  import { directMatch } from '../lib/api.js';
  import { etat } from '../lib/etat.svelte.js';
  import { cote, heure, instant, nombre, pourcent, ton } from '../lib/format.js';
  let { match, fermer } = $props();
  let boite, d = $state.raw(null), erreur = $state(''), lay = $state(false);
  const noms = $derived(match.joueurs.map((j) => j.nom)), court = (n) => n.split(' ')[0], euros = (v, s = true) => `${nombre(v, 2, s)}\u00a0€`;
  $effect(() => { boite.showModal(); });
  $effect(() => { match; directMatch(match.event_ids).then((r) => { d = r; erreur = ''; }).catch((x) => (erreur = x.message)); });
  const courbe = (k) => (d?.serie ?? []).filter((r) => r[k] > 1).map((r) => [instant(r.t), r[k]]);
  const S = $derived([{ nom: 'back a', points: courbe('back_odds_a'), couleur: '#60a5fa', escalier: true }, { nom: 'back b', points: courbe('back_odds_b'), couleur: '#f472b6', escalier: true }, ...(lay ? [{ nom: 'lay a', points: courbe('lay_odds_a'), couleur: '#60a5fa', tirets: '3 4', large: 1.2, escalier: true }, { nom: 'lay b', points: courbe('lay_odds_b'), couleur: '#f472b6', tirets: '3 4', large: 1.2, escalier: true }] : [])].filter((s) => s.points.length > 1));
  const temps = $derived.by(() => { const t = S.flatMap((s) => s.points.map((p) => p[0])); if (!t.length) return []; const a = Math.min(...t), b = Math.max(...t), pas = [5, 10, 15, 30, 60].map((m) => m * 6e4).find((p) => (b - a) / p < 6) ?? 36e5, out = []; for (let x = Math.ceil(a / pas) * pas; x <= b; x += pas) out.push([x, heure(x)]); return out; });
  const lire = (x) => { const s = d.serie, r = s.reduce((m, q) => (Math.abs(instant(q.t) - x) < Math.abs(instant(m.t) - x) ? q : m)); return { x: instant(r.t), texte: `${heure(instant(r.t))} ${r.score ?? ''} ${r.points ?? ''} : ${cote(r.back_odds_a)} et ${cote(r.back_odds_b)}` }; };
  const breaks = $derived((d?.jeux ?? []).filter((j) => j.break).length);
</script>

<dialog bind:this={boite} onclose={fermer} onclick={(e) => e.target === boite && boite.close()} aria-label="{noms[0]} contre {noms[1]}, en direct">
  <div class="dedans">
    <button type="button" class="x" aria-label="Fermer" onclick={() => boite.close()}><Icone nom="fermer" taille={18} /></button>
    <p class="discret">{match.competition}, {match.tournoi}</p>
    <div class="score">{#each match.joueurs as j, i (i)}<h2>{#if j.sert}<i title="au service"></i>{/if}{j.nom}</h2><p>{#each j.jeux as n, k (k)}<b class={{ dernier: k === j.jeux.length - 1 }}>{n}</b>{/each}<b class="pt">{j.point}</b></p>{/each}</div>
    {#if erreur}<p class="vide" role="alert">{erreur}</p>{:else if !d}<p class="vide">Lecture…</p>{:else}
      {#if d.chance_a !== null}<div class="chance" role="img" aria-label="Le marché donne {nombre(d.chance_a * 100)} % à {noms[0]}"><span style:width="{d.chance_a * 100}%">{court(noms[0])} {nombre(d.chance_a * 100)} %</span><span>{nombre(100 - d.chance_a * 100)} % {court(noms[1])}</span></div>{/if}
      {#if !etat.unites}{#each Object.entries(d.positions) as [c, p] (c)}{@render position(c, p)}{/each}{#if Object.keys(d.positions).length}<p class="note">Cash-out indicatif : meilleur prix affiché, commission déduite. OrbitX applique son propre écart.</p>{/if}{#if d.non_rattaches}<p class="discret">{d.non_rattaches} pari(s) sur ce match n'ont pas pu être rattachés à un joueur.</p>{/if}{/if}
      <div class="entete tt"><h3>Cotes, au back</h3><button type="button" class="lien" aria-pressed={lay} onclick={() => (lay = !lay)}>{lay ? 'Masquer le lay' : 'Montrer le lay'}</button></div>
      {#if S.length}<Graphe nom="Cotes pendant le match" hauteur={240} log ecrireY={(v) => nombre(v, v < 2 ? 2 : v < 10 ? 1 : 0)} reperesY={[1.01, 1.1, 1.25, 1.5, 2, 3, 5, 10, 20, 50, 100, 300, 1000]} series={S} reperesX={temps} {lire} /><p class="leg"><span style:--t="#60a5fa">{noms[0]}</span><span style:--t="#f472b6">{noms[1]}</span></p>{:else}<p class="discret">Ce match n'a pas de marché apparié : score seul.</p>{/if}
      {#if d.jeux.length}<h3>Jeu par jeu</h3><p class="discret">{d.jeux.length} jeux, {breaks} {breaks > 1 ? 'breaks' : 'break'}. Chaque case est le jeu de service d'un joueur, pleine s'il l'a perdu.</p>
        <div class="jeux" style:--n={d.jeux.length}>{#each [0, 1] as s (s)}<span>{court(noms[s])}</span>{#each d.jeux as j, i (i)}<i class={{ sert: j.serveur === s, brise: j.serveur === s && j.break }} title={j.serveur === s ? `Jeu ${j.jeu ?? i + 1} : ${j.break ? 'break' : 'service tenu'}` : undefined}></i>{/each}{/each}</div>{/if}
      {#if d.statistiques.length}<h3>Statistiques</h3><table><tbody>{#each d.statistiques as s (s.nom)}<tr><td class={{ plus: s.a > s.b }}>{nombre(s.a)}</td><th>{s.nom}</th><td class={{ plus: s.b > s.a }}>{nombre(s.b)}</td></tr>{/each}</tbody></table>{/if}
    {/if}
  </div>
</dialog>

{#snippet position(c, p)}
  <article class={p.sens}><p class="tete"><b>{noms[c === 'a' ? 0 : 1]}</b><em>{p.sens}</em>{#if p.sens === 'lay'}<span>donc sur {noms[c === 'a' ? 1 : 0]}</span>{/if}</p>
    <dl><div><dt>Risque</dt><dd class="a">{euros(p.mise, false)}</dd></div><div><dt>Gain si gagné</dt><dd class="v">{euros(p.gain)}</dd></div><div><dt>Cash-out</dt><dd class={ton(p.cash_out)}>{p.cash_out === null ? '—' : euros(p.cash_out)}</dd></div>
      <div><dt>Cote obtenue</dt><dd>{cote(p.cote_equivalente)}</dd></div><div><dt>Modèle</dt><dd>{cote(p.cote_modele)}</dd></div><div><dt>Valeur</dt><dd class={ton(p.valeur)}>{p.valeur === null ? '—' : pourcent(p.valeur * 100)}</dd></div></dl>
  </article>
{/snippet}

<style>
  dialog { position: fixed; inset: 0 0 0 auto; width: min(560px, 100vw); height: 100dvh; max-height: none; max-width: none; margin: 0; padding: 0; border: 0; border-left: 1px solid var(--trait2); background: #16181e; color: inherit; overflow-y: auto; } dialog::backdrop { background: rgb(0 0 0 / 0.55); } .dedans { position: relative; padding: 22px 24px 40px; } .x { position: absolute; top: 14px; right: 14px; width: 42px; height: 42px; display: grid; place-items: center; color: var(--e2); }
  .score { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 4px 16px; align-items: center; margin: 8px 0 16px; padding-right: 30px; } .score h2 { font-size: 22px; display: flex; align-items: center; gap: 9px; } .score h2 i { width: 9px; height: 9px; border-radius: 50%; background: #d9f24b; } .score p { display: flex; gap: 4px; } .score b { width: 26px; text-align: center; font-size: 20px; font-weight: 400; color: var(--e2); } .score .dernier { color: #fff; font-weight: 700; } .score .pt { width: 38px; color: var(--vert); font-weight: 700; }
  .chance { display: flex; height: 30px; border-radius: 8px; overflow: hidden; background: rgb(244 114 182 / 0.24); font-size: 15px; line-height: 30px; margin-bottom: 14px; white-space: nowrap; } .chance span { padding: 0 10px; } .chance span:first-child { background: rgb(96 165 250 / 0.34); } .chance span:last-child { margin-left: auto; }
  article { --k: var(--bleu); border: 1px solid color-mix(in srgb, var(--k) 40%, transparent); border-radius: 12px; padding: 12px 16px; margin-bottom: 12px; background: rgb(255 255 255 / 0.02); } article.lay { --k: var(--wta); } .tete { display: flex; align-items: center; gap: 9px; flex-wrap: wrap; } .tete b { font-size: 18px; } em { font-style: normal; font-size: 15px; color: var(--k); border: 1px solid; border-radius: 5px; padding: 0 7px; line-height: 21px; } .tete span, dt, .note { color: var(--e2); } .note { font-size: 15px; margin-top: 8px; } dl { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px 14px; margin-top: 10px; } dt { font-size: 15px; } dd { font-weight: 600; font-size: 18px; }
  .tt { margin: 22px 0 8px; } h3 { margin: 22px 0 6px; } .tt h3 { margin: 0; } .lien { text-decoration: underline; text-underline-offset: 4px; color: var(--e2); min-height: 32px; } .leg { display: flex; gap: 20px; color: var(--e2); } .leg span::before { content: ''; display: inline-block; width: 16px; border-top: 2px solid var(--t); vertical-align: 5px; margin-right: 8px; }
  .jeux { display: grid; grid-template-columns: minmax(70px, auto) repeat(var(--n), minmax(5px, 1fr)); gap: 4px 3px; align-items: center; margin-top: 10px; } .jeux span { color: var(--e2); font-size: 15px; padding-right: 8px; } .jeux i { height: 18px; border-radius: 3px; } .jeux .sert { box-shadow: inset 0 0 0 1.5px var(--e3); } .jeux .brise { background: var(--rouge); box-shadow: none; }
  table { width: 100%; border-collapse: collapse; } td, th { padding: 7px 0; border-top: 1px solid var(--trait); } th { font-weight: 400; color: var(--e2); } td { width: 60px; } td:last-child { text-align: right; } .plus { font-weight: 700; }
  @media (max-width: 600px) { .dedans { padding: 20px 16px 36px; } .score h2 { font-size: 19px; } }
</style>
