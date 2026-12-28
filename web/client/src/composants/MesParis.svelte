<script>
  // Tes paris, jour apres jour, en petites cartes : ou, quand, qui, et combien.
  // Survoler un pari regle le montre sur la courbe ; le toucher ouvre sa fiche.
  import Emo from './Emo.svelte';
  import Icone from './Icone.svelte';
  import Suite from './Suite.svelte';
  import { survol } from '../lib/bulle.svelte.js';
  import { groupes as situer, suites } from '../lib/calculs.js';
  import { large } from '../lib/ecran.svelte.js';
  import { etat, filtrer, precis, ramener } from '../lib/etat.svelte.js';
  import { cote, date, heure, instant, jourDe, pluriel, pourcent, ton, uniques } from '../lib/format.js';
  import { calme } from '../lib/mouvement.js';
  import { enDirect, sets } from '../lib/paris.js';
  let { vise = $bindable(null) } = $props();
  // Au telephone la liste n'a pas son propre ascenseur : elle s'arrete a la veille,
  // sinon on n'atteindrait jamais ce qui vient dessous.
  const etroit = matchMedia('(max-width: 900px)').matches, PAS = etroit ? 1 : 6;
  let voulu = $state(null), montre = $state(null), combien = $state(PAS), cadre = $state();

  const auj = $derived(jourDe(etat.maintenant)), finis = $derived(etat.retenus);
  const tous = $derived(etat.enCours ? uniques(etat.suivi.en_cours, (p) => `e${p.id}${p.joueur}`).map((p) => ({ ...p, g: situer(p), t: instant(p.quand), jour: jourDe(instant(p.quand)), score: p.commence ? enDirect(etat.direct, p) : null })) : []), P = $derived(filtrer(tous, { ...etat.f, per: null }));
  const directs = $derived(P.filter((p) => p.commence)), avenir = $derived(P.filter((p) => !p.commence)), parJour = $derived.by(() => { const M = new Map(); for (const o of finis) { const l = M.get(o.jour); if (l) l.unshift(o); else M.set(o.jour, [o]); } return M; });
  const jours = $derived([...new Set([...parJour.keys(), ...avenir.map((p) => p.jour).filter((j) => !Number.isNaN(j)), ...(etat.enCours ? [auj] : [])])].sort((a, b) => a - b)), jour = $derived(jours.includes(voulu) ? voulu : etat.enCours ? auj : jours.at(-1)), rang = $derived(jours.indexOf(jour));
  const nomJour = (j) => (etat.enCours && j - auj === 0 ? 'Aujourd’hui' : etat.enCours && auj - j === 1 ? 'Hier' : etat.enCours && j - auj === 1 ? 'Demain' : date(j, etat.saison === 'Toutes'));
  const passes = $derived([...parJour.keys()].filter((j) => j <= jour).sort((a, b) => b - a)), somme = (l) => l.reduce((a, o) => a + o.gain, 0), duJour = $derived(avenir.filter((p) => p.jour === jour || (jour === auj && Number.isNaN(p.jour))));
  /** La serie en cours, des qu'elle compte. */
  const serie = $derived.by(() => { const s = etat.enCours ? suites(etat.paris).at(-1) : null; return s && s.longueur >= 3 ? s : null; });
  function aller(n) { voulu = jours[rang + n]; combien = PAS; cadre.scrollTop = 0; }
  // Un point touche sur la courbe : la liste va a son jour, et sa carte se detache.
  $effect(() => { if (!vise) return; voulu = vise.jour; combien = PAS; montre = vise.rang; vise = null; requestAnimationFrame(() => { const c = cadre.querySelector('[aria-current]'); c?.scrollIntoView({ block: 'nearest', behavior: calme ? 'auto' : 'smooth' }); c?.focus({ preventScroll: true }); }); });
  $effect(() => { etat.saison; voulu = null; montre = null; });
  const dire = (o, mise) => ({ classe: o.circuit, titre: o.joueur, sous: [o.circuit, o.tour, o.surface].filter(Boolean).join(', '), lignes: [['Mise', precis(mise, false)], ['Prédiction', cote(o.juste)], ['Marge', pourcent(o.marge)]] });
</script>

{#snippet carte(o, { h, vif = false, sets = null, montant, sous, teinte, entrer = null, sortir = null })}<button type="button" class={['m', o.circuit, teinte, { vif, regle: 'rang' in o }]} aria-current={o.rang !== undefined && o.rang === montre ? 'true' : undefined} onclick={() => (etat.fiche = o)} {@attach survol(() => dire(o, 'rang' in o ? o.mise : ramener(o.mise, o.mise)), entrer, sortir, large.current ? 'gauche' : 'dessus')}>
  <span class="ou"><Emo de={o.circuit} /><span>{o.tournoi}</span><b>{h}</b></span>
  <span class="j"><b>{o.joueur}</b><span>{o.adverse}</span></span>
  {#if sets}<span class="sets2">{#each sets as l, i (i)}<span>{#each l as [n, w], k (k)}<b class={w}>{n}</b>{/each}</span>{/each}</span>{:else}<span></span>{/if}
  <span class="f"><b>{montant}</b><small>{sous}</small></span></button>{/snippet}

{#snippet attente(p, d = p.score)}{@render carte(p, { h: p.commence ? (d ? `${d.set}${d.set > 1 ? 'e' : 'er'} set` : 'en cours') : heure(p.t), vif: p.commence, sets: d && d.joueurs.map((j, i) => [...j.jeux.map((n, k) => [n, k === j.jeux.length - 1 || +n > +d.joueurs[1 - i].jeux[k] ? 'w' : '']), [j.point, 'pt']]), montant: d && d.sortie !== null ? precis(ramener(d.sortie, p.mise)) : precis(ramener(p.possible, p.mise)), sous: d && d.sortie !== null ? 'cash out' : `${precis(ramener(p.mise, p.mise), false)} à ${cote(p.cote)}`, teinte: d && d.sortie !== null ? ton(d.sortie) : 'attend' })}{/snippet}
{#snippet regle(o, S = sets(o))}{@render carte(o, { h: heure(o.t), sets: S && (o.gain < 0 ? [1, 0] : [0, 1]).map((k) => S.map((x) => [x[k], x[k] > x[1 - k] ? 'w' : ''])), montant: precis(o.gain), sous: S || !o.score ? `à ${cote(o.cote)}` : o.score, teinte: ton(o.gain), entrer: () => (etat.pointe = o.rang), sortir: () => (etat.pointe = null) })}{/snippet}

<section class="ct liste tab" aria-label="Mes paris"><div class="dedans" bind:this={cadre}>
  <header class="fixe"><h2><Emo de="Mes paris" />Mes paris</h2>{#if serie}<span class="serie {serie.gagnee ? 'v' : 'r'}" {@attach survol(() => ({ titre: `${serie.longueur} ${serie.gagnee ? 'gagnés' : 'perdus'} de suite`, lignes: [['Bilan', precis(serie.gain), ton(serie.gain)]] }), null, null, 'dessus')}><Emo de={serie.gagnee ? 'gagnant' : 'perdant'} />{serie.longueur}<small>&nbsp;de suite</small></span>{/if}<div class="jour"><button type="button" aria-label="Jour précédent" disabled={rang <= 0} onclick={() => aller(-1)}><Icone nom="gauche" taille={15} trait={2} /></button><span aria-live="polite">{jour === undefined ? '—' : nomJour(jour)}</span><button type="button" aria-label="Jour suivant" disabled={rang < 0 || rang >= jours.length - 1} onclick={() => aller(1)}><Icone nom="droite" taille={15} trait={2} /></button></div></header>
  {#if jour === auj && directs.length}<p class="titre"><i class="pouls"></i>En direct</p><div class="grille directs">{#each directs as p (p.cle)}{@render attente(p)}{/each}</div>{/if}
  {#if duJour.length}<p class="titre"><Emo de="À venir" />À venir<b>{pluriel(duJour.length, 'pari')}</b></p><div class="grille">{#each duJour as p (p.cle)}{@render attente(p)}{/each}</div>{:else if etat.enCours && jour === auj && !directs.length && !parJour.has(auj)}<p class="titre">Rien aujourd’hui</p>{/if}
  {#each passes.slice(0, combien) as j (j)}<p class="titre jourt"><Emo de="jour" /><span>{nomJour(j)}</span><b class={ton(somme(parJour.get(j)))}>{precis(somme(parJour.get(j)))}</b></p><div class="grille">{#each parJour.get(j) as o (o.rang)}{@render regle(o)}{/each}</div>{:else}{#if !duJour.length && !directs.length}<p class="titre">Aucun pari avec ces filtres</p>{/if}{/each}
  <Suite reste={passes.length - combien} auto={!etroit} texte="Jours précédents" plus={() => (combien += 6)} />
</div></section>

<style>
  .liste { position: relative; min-height: 460px; } .dedans { position: absolute; inset: 0; overflow-y: auto; overscroll-behavior: contain; scrollbar-width: none; padding: 0 12px 50px; } .liste::after { content: ''; position: absolute; inset: auto 0 0; height: 56px; background: linear-gradient(transparent, var(--carte)); pointer-events: none; } .fixe { position: sticky; top: 0; z-index: 2; background: linear-gradient(var(--carte) 82%, transparent); display: flex; align-items: center; padding: 20px 12px 14px; } h2 { margin-right: 12px; white-space: nowrap; } .serie small { color: inherit; } .liste { container-type: inline-size; } @container (max-width: 460px) { .serie small { display: none; } } .serie { padding: 3px 11px 4px 8px; border-radius: 99px; font-size: 15px; font-weight: 600; background: color-mix(in srgb, currentColor 14%, transparent); white-space: nowrap; } .jour { margin-left: auto; }
  .jour { display: flex; align-items: center; height: 36px; margin-right: -8px; } .jour button { width: 34px; height: 36px; display: grid; place-items: center; border-radius: 50%; color: var(--e2); transition: background 0.2s, color 0.2s, translate 0.25s var(--souple); } .jour button:hover:not(:disabled) { color: var(--encre); background: var(--leve); } .jour button:first-child:hover:not(:disabled) { translate: -2px; } .jour button:last-child:hover:not(:disabled) { translate: 2px; } .jour button:disabled { opacity: 0.3; cursor: default; } .jour span { min-width: 84px; text-align: center; }
  .titre { display: flex; align-items: center; gap: 9px; color: var(--e2); padding: 20px 8px 10px; } .titre b { margin-left: auto; font-weight: 500; } .jourt b { font-weight: 600; } .pouls { width: 8px; height: 8px; border-radius: 50%; background: var(--balle); animation: pouls 1.8s ease-out infinite; } @keyframes pouls { from { box-shadow: 0 0 0 0 color-mix(in srgb, var(--balle) 55%, transparent); } 70%, to { box-shadow: 0 0 0 9px transparent; } }
  .grille { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 300px), 1fr)); gap: 10px; }
  /* Une carte : sa teinte dit ce qui s'est passe. Bleu, ca attend ; vert, gagne ; rouge, perdu. */
  .m { --ici: var(--bleu); scroll-margin: 80px 0 62px; position: relative; overflow: hidden; display: grid; grid-template-columns: minmax(0, 1fr) auto auto; gap: 7px 14px; align-items: center; padding: 12px 16px 13px; border-radius: 14px; background: linear-gradient(105deg, var(--choix) 35%, color-mix(in srgb, var(--ici) 17%, var(--choix))); box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--ici) 20%, transparent); transition: translate 0.4s var(--souple), box-shadow 0.25s, opacity 0.25s; } .m.v { --ici: var(--vert); } .m.r { --ici: var(--rouge); } .m, .m.v, .m.r { color: var(--encre); }
  .m[aria-current] { box-shadow: inset 0 0 0 2px var(--encre); } .m:focus-visible { outline-offset: -2px; border-radius: 14px; }
  .ou { grid-column: 1 / -1; display: flex; align-items: center; gap: 9px; white-space: nowrap; font-size: 15px; color: var(--e2); } .ou span { overflow: hidden; text-overflow: ellipsis; } .ou b { margin-left: auto; font-weight: 500; color: var(--encre); } .vif .ou b { color: var(--balle); }
  .j { display: grid; white-space: nowrap; line-height: 1.4; } .j > * { overflow: hidden; text-overflow: ellipsis; } .j b { font-size: 17px; } .j span { color: var(--e2); }
  .f { display: grid; justify-items: end; white-space: nowrap; line-height: 1.35; } .f b { font-size: 20px; font-weight: 700; letter-spacing: -0.02em; color: color-mix(in srgb, var(--ici) 86%, white); } .attend .f b { color: var(--vert); }
  @media (hover: hover) { .m:hover { translate: 0 -2px; box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--ici) 62%, transparent), var(--ombre1); } .dedans:has(.m:hover) .m:not(:hover, [aria-current]) { opacity: 0.6; } }
  @media (max-width: 1100px) { .liste { min-height: 0; } .liste::after { display: none; } .dedans { position: static; max-height: 640px; padding-bottom: 10px; } } @media (max-width: 900px) { .dedans { max-height: none; padding-inline: 4px; } .fixe { position: static; padding: 16px 12px 8px; } .jour button { width: 44px; height: 44px; } }
</style>
