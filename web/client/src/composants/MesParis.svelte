<script>
  // Tes paris, jour apres jour, comme une page de scores. Une rangee s'ouvre sur
  // place ; la liste remonte le temps toute seule.
  import Icone from './Icone.svelte';
  import Suite from './Suite.svelte';
  import { groupes as situer } from '../lib/calculs.js';
  import { etat, precis, ramener } from '../lib/etat.svelte.js';
  import { cote, date, heure, instant, jourDe, pourcent, ton, uniques } from '../lib/format.js';
  import { ouvrir } from '../lib/mouvement.js';
  let { vise = $bindable(null) } = $props();
  const TERRAIN = { Dur: '#4a78e8', 'Terre battue': '#e0813c', Gazon: '#4fae5b' };
  // Au telephone la liste n'a pas son propre ascenseur : elle s'arrete a la veille,
  // sinon on n'atteindrait jamais ce qui vient dessous.
  const etroit = matchMedia('(max-width: 900px)').matches, PAS = etroit ? 1 : 6;
  let voulu = $state(null), vue = $state(''), touche = $state.raw(null), combien = $state(PAS), cadre = $state();

  const auj = $derived(jourDe(etat.maintenant)), finis = $derived(etat.retenus);
  const P = $derived(etat.enCours ? uniques(etat.suivi.en_cours, (p) => `e${p.id}${p.joueur}`).filter((p) => { const g = situer(p); return Object.entries(etat.f.filtres).every(([k, l]) => l.includes(g[k])); }).map((p) => ({ ...p, t: instant(p.quand), jour: jourDe(instant(p.quand)), score: p.commence ? enDirect(p) : null })) : []);
  /** Le match en cours qui porte ce pari, s'il est suivi en direct. */
  function enDirect(p) {
    const m = etat.direct?.en_cours.find((d) => d.joueurs.some((j) => j.nom === p.joueur) && d.joueurs.some((j) => j.nom === p.adverse));
    if (!m) return null;
    const l = m.joueurs.filter((j) => j.cash_out !== null && j.cash_out !== undefined);
    return { set: Math.max(1, m.joueurs[0].jeux.length), joueurs: [...m.joueurs].sort((a, b) => (b.nom === p.joueur) - (a.nom === p.joueur)), sortie: l.length ? l.reduce((a, j) => a + j.cash_out, 0) : null };
  }
  const directs = $derived(P.filter((p) => p.commence)), avenir = $derived(P.filter((p) => !p.commence)), parJour = $derived.by(() => { const M = new Map(); for (const o of finis) { const l = M.get(o.jour); if (l) l.unshift(o); else M.set(o.jour, [o]); } return M; });
  const jours = $derived([...new Set([...parJour.keys(), ...avenir.map((p) => p.jour).filter((j) => !Number.isNaN(j)), ...(etat.enCours ? [auj] : [])])].sort((a, b) => a - b)), jour = $derived(jours.includes(voulu) ? voulu : etat.enCours ? auj : jours.at(-1)), rang = $derived(jours.indexOf(jour));
  const nomJour = (j) => (etat.enCours && j - auj === 0 ? 'Aujourd’hui' : etat.enCours && auj - j === 1 ? 'Hier' : etat.enCours && j - auj === 1 ? 'Demain' : date(j, etat.saison === 'Toutes'));
  /** Un tournoi, son circuit, ses matchs. */
  const ranger = (l) => { const M = new Map(); for (const p of l) { const k = p.tournoi + p.circuit; if (M.has(k)) M.get(k).push(p); else M.set(k, [p]); } return [...M.values()]; };
  const passes = $derived([...parJour.keys()].filter((j) => j <= jour).sort((a, b) => b - a)), somme = (l) => l.reduce((a, o) => a + o.gain, 0);
  const suite = $derived(vue === 'venir' ? [...new Set(avenir.map((p) => p.jour))].map((j) => ({ j, l: ranger(avenir.filter((p) => Object.is(p.jour, j))) })) : []), duJour = $derived(vue === 'direct' ? ranger(directs) : ranger([...(jour === auj ? directs : []), ...avenir.filter((p) => p.jour === jour)]));

  // Sans rien toucher, le premier match en direct est ouvert.
  const ouvert = $derived(touche === null ? (jour === auj && directs[0]?.cle) || '' : touche);
  const basculer = (cle) => (touche = ouvert === cle ? '' : cle);
  function aller(n) { voulu = jours[rang + n]; vue = ''; combien = PAS; cadre.scrollTop = 0; }
  $effect(() => { if (!vise) return; voulu = vise.jour; vue = ''; combien = PAS; touche = `r${vise.rang}`; vise = null; requestAnimationFrame(() => { const r = cadre.querySelector('[aria-expanded=true]'); r?.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); r?.focus({ preventScroll: true }); }); });
  $effect(() => { etat.saison; voulu = null; touche = null; vue = ''; });

  /** Les sets, le vainqueur en tete. Un score abandonne reste ecrit tel quel. */
  function sets(o) {
    const S = (o.score ?? '').split(/\s+/).map((x) => /^(\d+)-(\d+)/.exec(x)?.slice(1).map(Number));
    if (!S.length || S.some((x) => !x)) return null;
    return S.filter(([a, b]) => a > b).length * 2 >= S.length ? S : S.map(([a, b]) => [b, a]);
  }
</script>

{#snippet tournoi(l)}<div class="tour {l[0].circuit}"><span class="tr"><Icone nom="coupe" taille={18} trait={1.5} /></span><div><b>{l[0].tournoi}</b><small style:--s={TERRAIN[l[0].surface] ?? 'var(--e3)'}>{[l[0].circuit, l[0].surface].filter(Boolean).join(', ')}</small></div></div>{#each l as p (p.cle)}{@render attente(p)}{/each}{/snippet}

{#snippet faits(o, mise)}<button type="button" class="faits4" aria-label="Toute la fiche de ce pari" onclick={() => (etat.fiche = o)}><span><small>Mise</small><b class="a">{precis(mise, false)}</b></span><span><small>Cote</small><b>{cote(o.cote)}</b></span><span><small>Prédiction</small><b>{cote(o.juste)}</b></span><span><small>Marge</small><b class="mg">{pourcent(o.marge)}</b></span></button>{/snippet}
{#snippet plus(o)}<button type="button" class="fiche" onclick={() => (etat.fiche = o)}>Toute la fiche<Icone nom="droite" taille={13} trait={2} /></button>{/snippet}

{#snippet attente(p)}<div class={['bloc', p.circuit, { ouvert: ouvert === p.cle }]}><button type="button" class="m" aria-expanded={ouvert === p.cle} onclick={() => basculer(p.cle)}>
  <span class="h">{heure(p.t)}{#if p.commence}<br /><b class="live">{p.score ? `${p.score.set}${p.score.set > 1 ? 'e' : 'er'} set` : 'en cours'}</b>{/if}</span>
  <span class="j"><span class="moi"><i>{p.joueur}</i></span><span><i>{p.adverse}</i></span></span>
  {#if p.score}<span class="sets">{#each p.score.joueurs as j, i (i)}<span>{#each j.jeux as n, k (k)}<b class={{ w: k === j.jeux.length - 1 || +n > +p.score.joueurs[1 - i].jeux[k] }}>{n}</b>{/each}<b class="pt">{j.point}</b></span>{/each}</span>
    <span class="f"><small>sortie</small><span class={ton(p.score.sortie)}>{precis(ramener(p.score.sortie, p.mise))}</span></span>
  {:else}<span class="h">{cote(p.cote)}</span><span class="f"><span class="v">{precis(ramener(p.possible, p.mise))}</span><small>{precis(ramener(p.mise, p.mise), false)}</small></span>{/if}</button>
  {#if ouvert === p.cle}<div transition:ouvrir>{@render faits(p, ramener(p.mise, p.mise))}{#if touche !== null}{@render plus(p)}{/if}</div>{/if}</div>{/snippet}

{#snippet regle(o, S = sets(o))}<div class={['bloc', o.circuit, { ouvert: ouvert === `r${o.rang}` }]}><button type="button" class="m" aria-expanded={ouvert === `r${o.rang}`} onclick={() => basculer(`r${o.rang}`)}>
  <span class="h">{heure(o.t)}<br />fini</span>
  <span class="j">{#each o.gain > 0 ? [o.joueur, o.adverse] : o.gain < 0 ? [o.adverse, o.joueur] : [o.joueur, o.adverse] as n, i (i)}<span class={{ moi: n === o.joueur, gagne: i === 0 && o.gain !== 0, perdu: i === 1 && o.gain !== 0 }}><i>{n}</i></span>{/each}</span>
  {#if S}<span class="sets">{#each [0, 1] as k (k)}<span>{#each S as x, i (i)}<b class={{ w: x[k] > x[1 - k] }}>{x[k]}</b>{/each}</span>{/each}</span>{:else}<span class="h">{o.score ?? ''}</span>{/if}
  <span class="f"><span class={ton(o.gain)}>{precis(o.gain)}</span><small>{cote(o.cote)}</small></span></button>
  {#if ouvert === `r${o.rang}`}<div transition:ouvrir>{@render faits(o, o.mise)}{@render plus(o)}</div>{/if}</div>{/snippet}

{#snippet journee(j, l)}<div class="tour jourt"><b>{nomJour(j)}</b><i class={ton(somme(l))}>{precis(somme(l))}</i></div>{#each l as o (o.rang)}{@render regle(o)}{/each}{/snippet}

<section class="ct liste tab" aria-label="Mes paris"><div class="dedans" bind:this={cadre}>
  <div class="fixe"><header><h2>Mes paris</h2><div class="jour"><button type="button" aria-label="Jour précédent" disabled={rang <= 0} onclick={() => aller(-1)}><Icone nom="gauche" taille={14} trait={2} /></button><span aria-live="polite">{jour === undefined ? '—' : nomJour(jour)}</span><button type="button" aria-label="Jour suivant" disabled={rang < 0 || rang >= jours.length - 1} onclick={() => aller(1)}><Icone nom="droite" taille={14} trait={2} /></button></div></header>
    {#if etat.enCours}<div class="puces">{#each [['direct', `Direct${directs.length ? ` ${directs.length}` : ''}`, directs.length], ['venir', `À venir ${avenir.length}`, avenir.length], ['finis', 'Terminés', vue === 'finis']] as [k, t, clair] (k)}<button type="button" class={['pp', k, { clair }]} aria-pressed={vue === k} onclick={() => { vue = vue === k ? '' : k; combien = PAS; cadre.scrollTop = 0; }}>{t}</button>{/each}</div>{/if}</div>
  {#if vue === 'venir'}{#each suite as g (String(g.j))}<div class="tour jourt"><b>{Number.isNaN(g.j) ? 'Heure inconnue' : nomJour(g.j)}</b></div>{#each g.l as l (l[0].cle)}{@render tournoi(l)}{/each}{:else}<p class="rien">Aucun pari en attente.</p>{/each}
  {:else}
    {#if vue !== 'finis'}{#each duJour as l (l[0].cle)}{@render tournoi(l)}{:else}{#if vue === 'direct'}<p class="rien">Aucun de tes paris ne se joue en ce moment.</p>{:else if etat.enCours && jour === auj && !parJour.has(auj)}<p class="rien">Rien aujourd’hui.</p>{/if}{/each}{/if}
    {#if vue !== 'direct'}{#each passes.slice(0, combien) as j (j)}{@render journee(j, parJour.get(j))}{:else}{#if !duJour.length || vue === 'finis'}<p class="rien">Aucun pari réglé avec ces filtres.</p>{/if}{/each}<Suite reste={passes.length - combien} auto={!etroit} texte="Jours précédents" plus={() => (combien += 6)} />{/if}
  {/if}
</div></section>

<style>
  .liste { position: relative; min-height: 420px; } .dedans { position: absolute; inset: 0; overflow-y: auto; overscroll-behavior: contain; scrollbar-width: none; padding-bottom: 40px; } .liste::after { content: ''; position: absolute; inset: auto 0 0; height: 46px; background: linear-gradient(transparent, var(--carte)); pointer-events: none; } .fixe { position: sticky; top: 0; z-index: 2; background: var(--carte); }
  header { display: flex; align-items: center; gap: 8px; padding: 14px 18px 10px; } h2 { margin-right: auto; } .jour { display: flex; align-items: center; height: 32px; border-radius: 99px; background: var(--leve); font-weight: 600; font-size: 14.500px; } .jour button { width: 33px; height: 32px; display: grid; place-items: center; color: var(--e2); position: relative; } .jour button:hover { color: var(--encre); } .jour button:disabled { opacity: 0.35; cursor: default; } .jour span { min-width: 74px; text-align: center; }
  .puces { display: flex; gap: 7px; padding: 0 18px 10px; } .clair { color: var(--encre); } .direct.clair { background: #3b1d22; color: #ff7b78; } .puces [aria-pressed='true'], .puces .direct[aria-pressed='true'] { background: var(--encre); color: #12141a; }
  .tour { display: flex; align-items: center; gap: 11px; padding: 9px 18px 7px; border-top: 1px solid var(--trait); } .tr { width: 30px; height: 30px; border-radius: 9px; background: color-mix(in srgb, var(--c) 18%, transparent); color: var(--c); display: grid; place-items: center; flex: none; } .tour b { display: block; font-size: 15px; line-height: 1.15; } .tour small { font-size: 13px; display: flex; align-items: center; gap: 6px; } .tour small::before { content: ''; width: 13px; height: 8px; border-radius: 2px; background: var(--s); } .jourt { padding-block: 10px; } .jourt i { font-style: normal; margin-left: auto; font-weight: 700; font-size: 14px; }
  .m { display: grid; grid-template-columns: 50px minmax(0, 1fr) auto 74px; gap: 0 10px; align-items: center; width: 100%; padding: 6px 18px; line-height: 1.3; font-weight: 500; transition: background 0.2s; } .m:hover { background: #1d212a; } .m:focus-visible { outline-offset: -3px; } .h { font-size: 13px; color: var(--e2); text-align: center; line-height: 1.45; } .live { color: #ff7b78; } .j { display: grid; gap: 2px; font-size: 15.500px; white-space: nowrap; } .j span { display: flex; align-items: center; gap: 7px; color: var(--e2); } .j i { font-style: normal; overflow: hidden; text-overflow: ellipsis; } .j .moi, .j .gagne { color: var(--encre); font-weight: 700; } .j .perdu { color: var(--e2); font-weight: 500; } .j .moi::after { content: ''; flex: none; width: 7px; height: 7px; border-radius: 50%; background: var(--c); }
  .sets { display: grid; gap: 2px; } .sets > span { display: flex; justify-content: flex-end; } .sets b { width: 19px; text-align: center; font-size: 15.500px; font-weight: 500; color: var(--e3); } .sets .w { color: var(--encre); font-weight: 700; } .sets .pt { color: var(--vert); width: 26px; font-weight: 700; } .f { text-align: right; font-weight: 700; white-space: nowrap; } .f > span { display: block; } .f small { display: block; font-size: 13px; font-weight: 500; }
  .bloc { transition: background 0.3s; } .ouvert { background: #1f232c; } .ouvert .m { padding-top: 11px; } .ouvert .m:hover { background: none; } .faits4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px; padding: 8px 18px 12px; width: 100%; } .faits4 > span { background: var(--leve2); border-radius: 10px; padding: 7px 4px; text-align: center; transition: background 0.2s; white-space: nowrap; } .faits4:hover > span { background: #343a47; } .faits4 small { display: block; font-size: 12.500px; font-weight: 500; } .faits4 b { font-size: 15.500px; } .mg { color: var(--bleu); }
  .fiche { display: flex; align-items: center; justify-content: center; gap: 6px; width: 100%; height: 36px; margin-top: -6px; padding-bottom: 6px; font-weight: 600; color: var(--e2); } .fiche:hover { color: var(--encre); } .rien { padding: 14px 18px; color: var(--e2); border-top: 1px solid var(--trait); }
  @media (max-width: 1100px) { .liste { min-height: 0; } .liste::after { display: none; } .dedans { position: static; padding-bottom: 6px; max-height: 620px; } } @media (max-width: 900px) { .dedans { max-height: none; } .fixe { position: static; } .jour { height: 42px; } .jour button { width: 42px; height: 42px; } .pp { height: 40px; } .m { padding: 8px 14px; gap: 0 8px; } header, .puces, .tour, .faits4 { padding-inline: 14px; } .fiche { height: 48px; } }
</style>
