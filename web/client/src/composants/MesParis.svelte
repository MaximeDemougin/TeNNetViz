<script>
  // Tes paris, jour apres jour. Survoler un pari le montre sur la courbe et fait
  // paraitre les sets ; le toucher l'ouvre sur place.
  import Icone from './Icone.svelte';
  import Suite from './Suite.svelte';
  import { survol } from '../lib/bulle.svelte.js';
  import { groupes as situer } from '../lib/calculs.js';
  import { etat, filtrer, precis, ramener } from '../lib/etat.svelte.js';
  import { cote, date, heure, instant, jourDe, pourcent, ton, uniques } from '../lib/format.js';
  import { calme, ouvrir } from '../lib/mouvement.js';
  import { enDirect, sets } from '../lib/paris.js';
  let { vise = $bindable(null) } = $props();
  // Au telephone la liste n'a pas son propre ascenseur : elle s'arrete a la veille,
  // sinon on n'atteindrait jamais ce qui vient dessous.
  const etroit = matchMedia('(max-width: 900px)').matches, PAS = etroit ? 1 : 6;
  let voulu = $state(null), touche = $state(''), combien = $state(PAS), cadre = $state();

  const auj = $derived(jourDe(etat.maintenant)), finis = $derived(etat.retenus);
  const tous = $derived(etat.enCours ? uniques(etat.suivi.en_cours, (p) => `e${p.id}${p.joueur}`).map((p) => ({ ...p, g: situer(p), t: instant(p.quand), jour: jourDe(instant(p.quand)), score: p.commence ? enDirect(etat.direct, p) : null })) : []), P = $derived(filtrer(tous, { ...etat.f, per: null }));
  const directs = $derived(P.filter((p) => p.commence)), avenir = $derived(P.filter((p) => !p.commence)), parJour = $derived.by(() => { const M = new Map(); for (const o of finis) { const l = M.get(o.jour); if (l) l.unshift(o); else M.set(o.jour, [o]); } return M; });
  const jours = $derived([...new Set([...parJour.keys(), ...avenir.map((p) => p.jour).filter((j) => !Number.isNaN(j)), ...(etat.enCours ? [auj] : [])])].sort((a, b) => a - b)), jour = $derived(jours.includes(voulu) ? voulu : etat.enCours ? auj : jours.at(-1)), rang = $derived(jours.indexOf(jour));
  const nomJour = (j) => (etat.enCours && j - auj === 0 ? 'Aujourd’hui' : etat.enCours && auj - j === 1 ? 'Hier' : etat.enCours && j - auj === 1 ? 'Demain' : date(j, etat.saison === 'Toutes'));
  const passes = $derived([...parJour.keys()].filter((j) => j <= jour).sort((a, b) => b - a)), somme = (l) => l.reduce((a, o) => a + o.gain, 0), duJour = $derived(avenir.filter((p) => p.jour === jour || (jour === auj && Number.isNaN(p.jour))));
  /** Ouvert au bas de la liste, un pari se montre en entier. */
  function basculer(cle) { touche = touche === cle ? '' : cle; if (touche) setTimeout(() => cadre?.querySelector('.ouvert')?.scrollIntoView({ block: 'nearest', behavior: calme ? 'auto' : 'smooth' }), 260); }
  function aller(n) { voulu = jours[rang + n]; combien = PAS; cadre.scrollTop = 0; }
  $effect(() => { if (!vise) return; voulu = vise.jour; combien = PAS; touche = `r${vise.rang}`; vise = null; requestAnimationFrame(() => { const r = cadre.querySelector('[aria-expanded=true]'); r?.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); r?.focus({ preventScroll: true }); }); });
  $effect(() => { etat.saison; voulu = null; touche = ''; });
  const dire = (o, mise) => ({ classe: o.circuit, titre: o.tournoi, sous: [o.circuit, o.tour, o.surface].filter(Boolean).join(', '), lignes: [['Mise', precis(mise, false)], ['Cote', cote(o.cote)], ['Marge', pourcent(o.marge)]] });
</script>

{#snippet detail(o, mise)}<div transition:ouvrir><div class="detail"><span class="a"><small>Mise</small><b>{precis(mise, false)}</b></span><span><small>Cote</small><b>{cote(o.cote)}</b></span><span><small>Prédiction</small><b>{cote(o.juste)}</b></span><span class={o.marge < 0 ? 'r' : 'b'}><small>Marge</small><b>{pourcent(o.marge)}</b></span><button type="button" class="fiche" onclick={() => (etat.fiche = o)}>Voir la fiche<Icone nom="droite" taille={14} trait={2} /></button></div></div>{/snippet}

{#snippet attente(p)}<div class={['bloc', p.circuit, { ouvert: touche === p.cle }]}><button type="button" class="m" aria-expanded={touche === p.cle} onclick={() => basculer(p.cle)} {@attach survol(() => (touche === p.cle ? null : dire(p, ramener(p.mise, p.mise))), null, null, 'gauche')}>
  <span class="h">{#if p.commence}<b class="live">{p.score ? `${p.score.set}${p.score.set > 1 ? 'e' : 'er'} set` : 'en cours'}</b>{:else}{heure(p.t)}{/if}</span>
  <span class="j"><b>{p.joueur}</b><span>{p.adverse}</span></span>
  {#if p.score}<span class="sets2">{#each p.score.joueurs as j, i (i)}<span>{#each j.jeux as n, k (k)}<b class={{ w: k === j.jeux.length - 1 || +n > +p.score.joueurs[1 - i].jeux[k] }}>{n}</b>{/each}<b class="pt">{j.point}</b></span>{/each}</span><span class="f {ton(p.score.sortie)}">{precis(ramener(p.score.sortie, p.mise))}</span>
  {:else}<span></span><span class="f">{precis(ramener(p.possible, p.mise))}</span>{/if}</button>
  {#if touche === p.cle}{@render detail(p, ramener(p.mise, p.mise))}{/if}</div>{/snippet}

{#snippet regle(o, S = sets(o))}<div class={['bloc', o.circuit, { ouvert: touche === `r${o.rang}`, gagne: o.gain > 0, perdu: o.gain < 0 }]}><button type="button" class="m" aria-expanded={touche === `r${o.rang}`} onclick={() => basculer(`r${o.rang}`)} {@attach survol(() => (touche === `r${o.rang}` ? null : dire(o, o.mise)), () => (etat.pointe = o.rang), () => (etat.pointe = null), 'gauche')}>
  <span class="h">{heure(o.t)}</span>
  <span class="j"><b>{o.joueur}</b><span>{o.adverse}</span></span>
  {#if S}<span class="sets2 cachees">{#each o.gain < 0 ? [1, 0] : [0, 1] as k (k)}<span>{#each S as x, i (i)}<b class={{ w: x[k] > x[1 - k] }}>{x[k]}</b>{/each}</span>{/each}</span>{:else}<span class="h cachees">{o.score ?? ''}</span>{/if}
  <span class="f {ton(o.gain)}">{precis(o.gain)}</span></button>
  {#if touche === `r${o.rang}`}{@render detail(o, o.mise)}{/if}</div>{/snippet}

<section class="ct liste tab" aria-label="Mes paris"><div class="dedans" bind:this={cadre}>
  <header class="fixe"><h2>Mes paris</h2><div class="jour"><button type="button" aria-label="Jour précédent" disabled={rang <= 0} onclick={() => aller(-1)}><Icone nom="gauche" taille={15} trait={2} /></button><span aria-live="polite">{jour === undefined ? '—' : nomJour(jour)}</span><button type="button" aria-label="Jour suivant" disabled={rang < 0 || rang >= jours.length - 1} onclick={() => aller(1)}><Icone nom="droite" taille={15} trait={2} /></button></div></header>
  {#if jour === auj && directs.length}<p class="titre"><i class="pouls"></i>En direct</p>{#each directs as p (p.cle)}{@render attente(p)}{/each}{/if}
  {#if duJour.length}<p class="titre">À venir</p>{#each duJour as p (p.cle)}{@render attente(p)}{/each}{:else if etat.enCours && jour === auj && !directs.length && !parJour.has(auj)}<p class="titre">Rien aujourd’hui</p>{/if}
  {#each passes.slice(0, combien) as j (j)}<p class="titre jourt">{nomJour(j)}<b class={ton(somme(parJour.get(j)))}>{precis(somme(parJour.get(j)))}</b></p>{#each parJour.get(j) as o (o.rang)}{@render regle(o)}{/each}{:else}{#if !duJour.length && !directs.length}<p class="titre">Aucun pari avec ces filtres</p>{/if}{/each}
  <Suite reste={passes.length - combien} auto={!etroit} texte="Jours précédents" plus={() => (combien += 6)} />
</div></section>

<style>
  .liste { position: relative; min-height: 460px; } .dedans { position: absolute; inset: 0; overflow-y: auto; overscroll-behavior: contain; scrollbar-width: none; padding: 0 12px 50px; } .liste::after { content: ''; position: absolute; inset: auto 0 0; height: 56px; background: linear-gradient(transparent, var(--carte)); pointer-events: none; } .fixe { position: sticky; top: 0; z-index: 2; background: linear-gradient(var(--carte) 82%, transparent); display: flex; align-items: center; padding: 20px 12px 14px; } h2 { margin-right: auto; }
  .jour { display: flex; align-items: center; height: 36px; margin-right: -8px; } .jour button { width: 34px; height: 36px; display: grid; place-items: center; border-radius: 50%; color: var(--e2); transition: background 0.2s, color 0.2s, translate 0.25s var(--souple); } .jour button:hover:not(:disabled) { color: var(--encre); background: var(--leve); } .jour button:first-child:hover:not(:disabled) { translate: -2px; } .jour button:last-child:hover:not(:disabled) { translate: 2px; } .jour button:disabled { opacity: 0.3; cursor: default; } .jour span { min-width: 84px; text-align: center; }
  .titre { display: flex; align-items: center; gap: 9px; color: var(--e2); padding: 16px 12px 6px; } .titre b { margin-left: auto; } .pouls { width: 8px; height: 8px; border-radius: 50%; background: var(--rouge); animation: pouls 1.8s ease-out infinite; } @keyframes pouls { from { box-shadow: 0 0 0 0 rgb(243 105 104 / 0.6); } 70%, to { box-shadow: 0 0 0 9px rgb(243 105 104 / 0); } }
  .m { position: relative; display: grid; grid-template-columns: 54px minmax(0, 1fr) auto auto; gap: 0 10px; align-items: center; width: 100%; padding: 9px 12px; border-radius: 14px; transition: background 0.18s, opacity 0.25s; } .m::before { content: ''; position: absolute; left: 0; top: 50%; width: 4px; height: 0; border-radius: 4px; background: var(--c); transition: height 0.3s var(--souple), top 0.3s var(--souple); } .m:focus-visible { outline-offset: -2px; } .h { color: var(--e3); white-space: nowrap; } .live { color: #ff8785; } .j { display: grid; white-space: nowrap; } .j > * { overflow: hidden; text-overflow: ellipsis; } .j b { font-size: 16px; } .j span { color: var(--e2); } .f { text-align: right; white-space: nowrap; font-weight: 600; } .cachees { transition: opacity 0.2s, translate 0.35s var(--souple); }
  .bloc { scroll-margin: 80px 0 62px; border-radius: 16px; transition: background 0.3s; } .ouvert { --ici: var(--bleu); margin: 6px 0; background: linear-gradient(160deg, color-mix(in srgb, var(--ici) 20%, var(--choix)), var(--choix) 62%); box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--ici) 38%, transparent); } .ouvert.gagne { --ici: var(--vert); } .ouvert.perdu { --ici: var(--rouge); } .ouvert .f { font-size: 21px; font-weight: 700; letter-spacing: -0.02em; } .ouvert .j b { font-size: 18px; } .detail { padding: 4px 12px 12px; display: grid; grid-template-columns: repeat(auto-fit, minmax(76px, 1fr)); gap: 7px; } .detail > span { display: grid; justify-items: center; gap: 1px; padding: 9px 4px 10px; border-radius: 13px; white-space: nowrap; background: color-mix(in srgb, currentColor 11%, transparent); } .detail > span:not(.a, .b, .r) { background: rgb(255 255 255 / 0.06); } .detail b { font-size: 18px; font-weight: 700; letter-spacing: -0.01em; } .fiche { grid-column: 1 / -1; display: flex; align-items: center; justify-content: center; gap: 7px; min-height: 40px; border-radius: 13px; color: var(--e2); transition: color 0.2s, background 0.2s; } .fiche:hover { color: var(--encre); background: rgb(255 255 255 / 0.07); }
  @media (hover: hover) { .cachees { opacity: 0; translate: 8px; } .m:hover .cachees, .m:focus-visible .cachees, .ouvert .cachees { opacity: 1; translate: 0; } .dedans:has(.m:hover) .m:not(:hover, [aria-expanded='true']) { opacity: 0.45; } .m:hover { background: var(--survol); } .ouvert .m:hover { background: none; } .m:hover::before { height: 30px; top: calc(50% - 15px); } }
  @media (max-width: 1100px) { .liste { min-height: 0; } .liste::after { display: none; } .dedans { position: static; max-height: 640px; padding-bottom: 10px; } } @media (max-width: 900px) { .dedans { max-height: none; padding-inline: 4px; } .fixe { position: static; padding: 16px 12px 8px; } .jour button { width: 44px; height: 44px; } .m { grid-template-columns: 50px minmax(0, 1fr) auto 78px; gap: 0 8px; } .fiche { min-height: 46px; } }
</style>
