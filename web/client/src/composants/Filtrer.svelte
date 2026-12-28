<script>
  // Le detail des filtres, derriere un bouton : une ligne par critere, et en bas
  // ce qu'il reste. `sur` : le jeu de filtres ; `liste` : ce qu'on filtre.
  import Emo from './Emo.svelte';
  import { fly } from 'svelte/transition';
  import { cubicOut } from 'svelte/easing';
  import Glissiere from './Glissiere.svelte';
  import Icone from './Icone.svelte';
  import { survol } from '../lib/bulle.svelte.js';
  import { ORDRES, sansAccents, synthese } from '../lib/calculs.js';
  import { filtrer, lireBorne } from '../lib/filtre.svelte.js';
  import { argent, etat } from '../lib/etat.svelte.js';
  import { JOUR, nombre, pluriel, pourcent, ton } from '../lib/format.js';
  let { sur, liste, regles = false, quoi = 'pari' } = $props();
  let ouvert = $state(false), boite = $state(), dx = $state(0), q = $state(''), essai = $state.raw(null);
  const LARGEUR = 620, GROUPES = $derived([['Surface', 'Surface'], ['Catégorie', 'Tournoi'], ['Tour', 'Tour'], ...(regles ? [['Jour de la semaine', 'Jour']] : [])]);
  const CRANS = { cote: [1, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.8, 1.9, 2, 2.2, 2.4, 2.6, 2.8, 3, 3.5, 4, 5, 6, 8, 10, 15, 20, 50, 100, 1000], marge: [-100, -50, -20, -10, -5, -2, 0, 1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 30, 50, 100, 1000], mise: [0, 1, 2, 5, 8, 10, 12, 14, 16, 18, 20, 25, 30, 40, 50, 75, 100, 150, 200, 300, 500, 1000, 5000] };
  const n = $derived(Object.entries(sur.f.filtres).filter(([k]) => k !== 'Compétition').reduce((a, [, l]) => a + l.length, 0) + Object.keys(sur.f.bornes).length);
  /** Les crans utiles : de celui qui precede le plus petit a celui qui suit le plus grand. */
  const plages = $derived(!ouvert ? [] : [['cote', 'Cote', (v) => nombre(v, 2).replace(',', '.'), ''], ['marge', 'Marge', (v) => nombre(v, Number.isInteger(v) ? 0 : 1), ' %'], ...(etat.unites ? [] : [['mise', 'Mise', (v) => nombre(v, Number.isInteger(v) ? 0 : 2), ' €']])].flatMap(([cle, nom, ecrire, unite]) => {
    const v = liste.map(lireBorne[cle]).filter((x) => x !== null), C = CRANS[cle]; if (!v.length) return [];
    const a = v.reduce((m, x) => Math.min(m, x), Infinity), b = v.reduce((m, x) => Math.max(m, x), -Infinity), i = Math.max(0, C.findLastIndex((c) => c <= a)), j = C.findIndex((c) => c >= b), crans = C.slice(i, (j < 0 ? C.length : j) + 1);
    return crans.length > 2 ? [{ cle, nom, ecrire, unite, crans }] : [];
  }));
  const choix = $derived(!ouvert ? [] : GROUPES.map(([k, nom]) => { const la = new Set(liste.map((o) => o.g[k])); return { k, nom, noms: ORDRES[k].filter((x) => la.has(x)) }; }).filter((g) => g.noms.length > 1));
  const court = (x, k) => (k === 'Jour de la semaine' ? x.slice(0, 3) : x.replace(' de finale', '').replace('-finale', '').replace('Round Robin', 'Poules'));
  const f = $derived(essai ? { ...sur.f, bornes: { ...sur.f.bornes, [essai[0]]: essai[1] } } : sur.f), reste = $derived(ouvert ? filtrer(liste, f) : []), s = $derived(regles && reste.length ? synthese(reste) : null);
  /** Un filtre dit ce qu'il donne avant qu'on le touche. */
  const donne = (k, x) => { const l = filtrer(liste, sur.f, k).filter((o) => o.g[k] === x), t = regles && l.length ? synthese(l) : null; return { titre: x, lignes: [['Paris', nombre(l.length)], ...(t ? [['Gains', argent(t.gain), ton(t.gain)], ['ROI', pourcent(t.roi), ton(t.roi)]] : [])] }; };
  /** Un nom de joueur ou de tournoi, tape a moitie. */
  const trouves = $derived.by(() => {
    const t = sansAccents(q.trim()); if (!ouvert || t.length < 2) return [];
    return [['Joueur', 'joueur'], ['Nom du tournoi', 'tournoi']].flatMap(([k, quoi]) => { const M = new Map(); for (const o of liste) if (o.g[k]) M.set(o.g[k], (M.get(o.g[k]) ?? 0) + 1); return [...M].filter(([x]) => sansAccents(x).includes(t) && !sur.estFiltre(k, x)).map(([x, n]) => ({ k, x, n, quoi })); }).sort((a, b) => b.n - a.n).slice(0, 6);
  });
  function prendre(r) { sur.basculer(r.k, r.x); q = ''; }
  const jour = (j) => (j === null || j === undefined || !Number.isFinite(j) ? '' : new Date(j * JOUR).toISOString().slice(0, 10)), premier = $derived(regles && liste.length ? liste[0].jour : null), dernier = $derived(regles && liste.length ? liste.at(-1).jour : null);
  function dater(qui, v) { const j = v ? Date.parse(v) / JOUR : null; let [a, b] = sur.f.per ?? [premier, dernier]; if (qui) b = j ?? dernier; else a = j ?? premier; if (a > b) [a, b] = [b, a]; sur.choisirPeriode(a <= premier && b >= dernier ? null : [a, b]); }
  function basculer() {
    ouvert = !ouvert; q = ''; if (!ouvert) return;
    // Le volet reste dans la page, ou que soit son bouton.
    const r = boite.getBoundingClientRect(), g = document.querySelector('main').getBoundingClientRect().left + 16; dx = Math.max(g, Math.min(r.right - LARGEUR, innerWidth - LARGEUR - 16)) - r.left;
  }
</script>

<svelte:window onpointerdown={(e) => ouvert && !boite.contains(e.target) && (ouvert = false)} onkeydown={(e) => { if (e.key === 'Escape' && ouvert) { ouvert = false; boite.querySelector('button').focus(); } }} />
<div class="d" bind:this={boite}><button type="button" class="p" aria-expanded={ouvert} aria-haspopup="dialog" onclick={basculer}><Icone nom="filtre" taille={16} />Filtres{#if n}<b>{n}</b>{/if}</button>
  {#if ouvert}<div class="volet" role="dialog" aria-label="Filtres" style:left="{dx}px" style:--l="{LARGEUR}px" transition:fly={{ y: -8, duration: 200, easing: cubicOut }}>
    <div class="lignes">
      <span>Chercher</span><div class="chercher"><input class="champ" type="search" placeholder="Un joueur, un tournoi" aria-label="Filtrer sur un joueur ou un tournoi" bind:value={q} onkeydown={(e) => e.key === 'Enter' && trouves[0] && prendre(trouves[0])} />
        {#if q.trim().length > 1}<ul>{#each trouves as r (r.k + r.x)}<li><button type="button" onclick={() => prendre(r)}><b>{r.x}</b><small>{r.quoi}, {pluriel(r.n, quoi)}</small></button></li>{:else}<li class="rien">Personne de ce nom.</li>{/each}</ul>{/if}
        {#each ['Joueur', 'Nom du tournoi'] as k (k)}{#each sur.f.filtres[k] ?? [] as x (x)}<button type="button" class="p" aria-pressed="true" onclick={() => sur.basculer(k, x)}>{x}<Icone nom="fermer" taille={11} trait={2.4} /></button>{/each}{/each}</div>
      {#if regles}<span>Dates</span><div class="dates"><input class="champ" type="date" aria-label="Du" min={jour(premier)} max={jour(dernier)} value={jour(sur.f.per?.[0] ?? premier)} onchange={(e) => dater(0, e.currentTarget.value)} /><span>au</span><input class="champ" type="date" aria-label="Au" min={jour(premier)} max={jour(dernier)} value={jour(sur.f.per?.[1] ?? dernier)} onchange={(e) => dater(1, e.currentTarget.value)} /></div>{/if}
      {#each plages as p (p.cle)}<span>{p.nom}{#if p.unite}<small>{p.unite}</small>{/if}</span><Glissiere nom={p.nom} crans={p.crans} ecrire={p.ecrire} unite={p.unite} valeur={sur.f.bornes[p.cle] ?? null} essayer={(b) => (essai = [p.cle, b])} changer={(b) => { essai = null; sur.borner(p.cle, b); }} />{/each}
      {#each choix as g (g.k)}<span>{g.nom}</span><div class="mots">{#each g.noms as x (x)}<button type="button" class="p" aria-label={x} aria-pressed={sur.estFiltre(g.k, x)} onclick={() => sur.basculer(g.k, x)} {@attach survol(() => donne(g.k, x), null, null, 'dessus')}>{#if g.k !== 'Tour'}<Emo de={x} />{/if}{court(x, g.k)}</button>{/each}</div>{/each}
    </div>
    <footer class="tab"><p><b>{pluriel(reste.length, quoi)}</b>{#if s}<b class={ton(s.gain)}>{argent(s.gain)}</b><span>ROI <b class={ton(s.roi)}>{pourcent(s.roi)}</b></span>{/if}</p><button type="button" class="p" disabled={!n && !sur.f.per && !Object.keys(sur.f.filtres).length} onclick={() => sur.effacer()}>Tout effacer</button><button type="button" class="voir" onclick={() => (ouvert = false)}>Voir</button></footer>
  </div>{/if}
</div>

<style>
  .d { position: relative; } .d > .p b { min-width: 22px; text-align: center; border-radius: 99px; background: var(--vert); color: #0c1512; font-size: 15px; } .volet { position: absolute; z-index: 32; top: calc(100% + 8px); width: var(--l); max-height: min(680px, calc(100dvh - 130px)); display: flex; flex-direction: column; border-radius: 22px; background: var(--leve); box-shadow: 0 24px 70px rgb(0 0 0 / 0.6), inset 0 0 0 1px rgb(255 255 255 / 0.06); overflow: hidden; }
  .lignes { overflow-y: auto; scrollbar-width: thin; padding: 22px 24px 18px; display: grid; grid-template-columns: 78px minmax(0, 1fr); gap: 15px 18px; align-items: center; } .lignes > span { color: var(--e2); } .lignes small { font-size: 15px; color: var(--e3); }
  .mots, .chercher { display: flex; flex-wrap: wrap; gap: 6px; } .volet .p:not([aria-pressed='true']) { background: var(--leve2); } .volet .p:not([aria-pressed='true']):hover { background: var(--leve3); } .champ { height: 40px; border-radius: 12px; background: var(--leve2); padding: 0 14px; } .chercher { position: relative; } .chercher .champ { width: 100%; } .dates { display: flex; align-items: center; gap: 12px; color: var(--e2); } .dates .champ { flex: 1; color: var(--encre); color-scheme: dark; }
  ul { position: absolute; z-index: 2; inset: 46px 0 auto; padding: 6px; border-radius: 14px; background: var(--leve3); box-shadow: 0 18px 44px rgb(0 0 0 / 0.5); } li button { width: 100%; display: flex; justify-content: space-between; align-items: center; gap: 12px; min-height: 42px; padding: 0 12px; border-radius: 10px; } li button:hover, li button:focus-visible { background: var(--zero); outline: 0; } li b { font-weight: 500; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } li small { color: var(--e2); white-space: nowrap; } .rien { padding: 10px 12px; color: var(--e2); }
  footer { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 12px 24px; background: var(--leve2); } footer p { display: flex; gap: 18px; white-space: nowrap; } footer .p { background: none !important; } footer .p:disabled { opacity: 0.4; cursor: default; } .voir { display: none; }
  @media (max-width: 900px) { .d { position: static !important; } .volet { position: fixed; z-index: 40; left: 0 !important; top: auto; inset: auto 0 0; width: 100vw; max-height: 86dvh; border-radius: 22px 22px 0 0; } .volet .p { height: 44px; } .lignes { grid-template-columns: minmax(0, 1fr); gap: 7px; padding: 22px 18px 16px; } .lignes > span:not(:first-child) { margin-top: 9px; } .champ { height: 46px !important; } footer { padding: 10px 18px calc(12px + env(safe-area-inset-bottom)); } footer { flex-wrap: wrap; } footer p { gap: 12px; } footer .p { padding: 0 6px; } .voir { display: block; width: 100%; height: 50px; border-radius: 99px; background: var(--encre); color: var(--fond); font-weight: 600; text-align: center; } .dates .champ { padding: 0 10px; } }
</style>
