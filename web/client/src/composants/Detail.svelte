<script>
  // Les memes paris, ranges comme on veut. Chaque ligne filtre la page.
  import Choix from './Choix.svelte';
  import Fourchette from './Fourchette.svelte';
  import Tableau from './Tableau.svelte';
  import { DIMENSIONS, TEMPS, fourchette, regrouper } from '../lib/calculs.js';
  import { argent, etat } from '../lib/etat.svelte.js';
  import { cote, nombre, pluriel, pourcent, ton } from '../lib/format.js';
  let { paris } = $props();
  let dimension = $state('Compétition'), tri = $state.raw(null);
  const temps = $derived(TEMPS.includes(dimension)), groupes = $derived(regrouper(paris, dimension));
  // Une fourchette par semaine ou par jour ne dirait que « trop peu ».
  const lignes = $derived(['Semaine', 'Jour'].includes(dimension) ? groupes : groupes.map((g) => ({ ...g, ...fourchette(g.liste) })));
  $effect.pre(() => { dimension; tri = null; });
  const TEINTES = { ATP: '#10b981', WTA: '#ec4899', Doubles: '#8b5cf6', Dur: '#3772d1', 'Terre battue': '#b45715', Gazon: '#22a34f' }, PALETTE = ['#10b981', '#3b82f6', '#6366f1', '#8b5cf6', '#ec4899', '#ef4444', '#d97706', '#0d9488', '#64748b', '#a855f7', '#0284c7', '#65a30d'];
  const teinte = (g, i) => TEINTES[g.nom] ?? PALETTE[i % PALETTE.length], total = $derived(groupes.reduce((a, g) => a + g.mise, 0) || 1);
  const colonnes = $derived([
    { cle: 'nom', nom: dimension, val: (g) => (temps && dimension !== 'Jour de la semaine' ? g.debut : g.nom), ecrire: (g) => g.nom, gauche: true, ton: () => 'c' },
    { cle: 'paris', nom: 'Paris', val: (g) => g.paris, ecrire: (g) => nombre(g.paris) }, { cle: 'taux', nom: 'Gagnés', val: (g) => g.taux, ecrire: (g) => `${nombre(g.taux)} %`, large: true }, { cle: 'cote', nom: 'Cote moyenne', val: (g) => g.cote, ecrire: (g) => cote(g.cote), large: true },
    { cle: 'mise', nom: 'Mises', val: (g) => g.mise, ecrire: (g) => argent(g.mise, false, 0), ton: () => 'a', fort: true, large: true }, { cle: 'attendu', nom: 'Attendu', val: (g) => g.attendu, ecrire: (g) => argent(g.attendu), ton: () => 'b', large: true },
    { cle: 'gain', nom: 'Gains', val: (g) => g.gain, ecrire: (g) => argent(g.gain), ton: (g) => ton(g.gain), fort: true }, { cle: 'roi', nom: 'ROI', val: (g) => g.roi, ecrire: (g) => pourcent(g.roi), ton: (g) => ton(g.roi), fort: true },
    ...(['Semaine', 'Jour'].includes(dimension) ? [] : [{ cle: 'hasard', nom: 'Part du hasard', special: true, large: true }])]);
  const chrono = $derived(dimension === 'Jour de la semaine' ? groupes : [...groupes].reverse()), hi = $derived(Math.max(0, ...chrono.map((g) => g.gain))), lo = $derived(Math.min(0, ...chrono.map((g) => g.gain))), e = $derived(hi - lo || 1);
</script>

{#snippet special(c, g)}<Fourchette roi={g.roi} bas={g.bas} haut={g.haut} attendu={g.roiAttendu} verdict={g.verdict} />{/snippet}

<Choix nom="Regrouper par" options={DIMENSIONS} bind:valeur={dimension} />
{#if temps && chrono.length > 1}
  <div class="temps" role="group" aria-label="Gains par {dimension.toLowerCase()}">
    {#each chrono as g (g.nom)}<button type="button" class={{ n: g.gain < 0 }} aria-pressed={etat.estFiltre(dimension, g.nom)} title="{g.nom} : {argent(g.gain)}, {pluriel(g.paris, 'pari')}" style:--y="{((hi - Math.max(g.gain, 0)) / e) * 100}%" style:--h="{Math.max(0.8, (Math.abs(g.gain) / e) * 100)}%" onclick={() => etat.filtrerSur(dimension, g)}><span class="cache">{g.nom}</span></button>{/each}
  </div>
{:else if !temps && groupes.length > 1}
  <div class="barre" role="group" aria-label="Répartition des mises">{#each groupes as g, i (g.nom)}<button type="button" style:--t={teinte(g, i)} style:flex="{g.mise} 1 0" title="{g.nom} : {argent(g.mise, false, 0)} misés" onclick={() => etat.filtrerSur(dimension, g)}>{#if g.mise / total > 0.07}{nombre((g.mise / total) * 100)} %{/if}<span class="cache">{g.nom}</span></button>{/each}</div>
  <p class="legende">{#each groupes as g, i (g.nom)}<span style:--t={teinte(g, i)}>{g.nom}</span>{/each}</p>
{/if}
<Tableau {colonnes} {lignes} cle={(g) => g.nom} titre="Paris par {dimension.toLowerCase()}" bind:tri {special} clic={(g) => etat.filtrerSur(dimension, g)} choisi={(g) => etat.estFiltre(dimension, g.nom)} teinter={(g) => (dimension === 'Compétition' ? g.nom : '')} pas={30} vide="Aucun pari avec ces filtres." />

<style>
  .temps { height: 150px; display: flex; gap: 2px; margin: 14px 0 20px; } .temps button { flex: 1; position: relative; height: 100%; } .temps button::after { content: ''; position: absolute; left: 50%; translate: -50%; width: min(100%, 30px); top: var(--y); height: var(--h); border-radius: 2px; background: var(--vert); opacity: 0.85; } .temps .n::after { background: var(--rouge); } .temps button:hover::after, .temps [aria-pressed='true']::after { opacity: 1; filter: brightness(1.25); }
  .barre { display: flex; height: 26px; border-radius: 7px; overflow: hidden; margin-top: 14px; } .barre button { position: relative; background: var(--t); color: #fff; font-weight: 600; font-size: 14px; text-align: center; text-shadow: 0 1px 2px rgb(0 0 0 / 0.55); overflow: hidden; } .barre button:hover { filter: brightness(1.12); }
  .legende { display: flex; flex-wrap: wrap; gap: 3px 24px; margin: 9px 0 16px; font-size: 15px; color: var(--e2); } .legende span::before { content: ''; display: inline-block; width: 11px; height: 11px; border-radius: 3px; background: var(--t); margin-right: 8px; vertical-align: -1px; }
</style>
