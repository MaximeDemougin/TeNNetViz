<script>
  // Un journal qui defile tout seul. On remonte pour lire, il attend ; on revient en
  // bas, il repart. « Problemes du jour » range les memes ensemble.
  import { tick } from 'svelte';
  import Deroulant from './Deroulant.svelte';
  import Segments from './Segments.svelte';
  import * as api from '../lib/api.js';
  import { sansAccents } from '../lib/calculs.js';
  import { nombre } from '../lib/format.js';
  let { serveurs } = $props();
  let noeud = $state('server1'), quoi = $state('bet_auto'), mode = $state('direct'), q = $state(''), erreur = $state(''), lignes = $state.raw(null), groupes = $state.raw(null), pause = $state(false), boite = $state(), suit = true;
  const ici = $derived(serveurs.find((x) => x.noeud === noeud) ?? serveurs[0]), nom = $derived(ici.journaux.find((j) => j.cle === quoi)?.nom ?? quoi);
  const t = $derived(sansAccents(q.trim())), va = (x) => sansAccents(x).includes(t), L = $derived((lignes ?? []).filter((l) => !t || va(l.t))), G = $derived((groupes ?? []).filter((g) => !t || va(g.texte)));
  const changerServeur = (n) => { noeud = n; if (!serveurs.find((x) => x.noeud === n).journaux.some((j) => j.cle === quoi)) quoi = 'bet_auto'; };
  $effect(() => {
    const [n, j, m] = [noeud, quoi, mode]; let fini = false, attente = 0, vu = '';
    lignes = groupes = null; erreur = ''; suit = true;
    // L'un apres l'autre : une lecture lente n'en empile pas dix.
    async function lire() {
      if (!document.hidden && !pause) try {
        const r = await api.journal(n, j, m === 'problemes', vu);
        if (fini) return;
        erreur = ''; vu = r.marque;
        if (r.groupes) groupes = r.groupes;
        if (r.lignes) { lignes = r.lignes; await tick(); if (suit && boite) boite.scrollTop = boite.scrollHeight; }
      } catch (x) { if (fini) return; erreur = x.message; }
      if (!fini) attente = setTimeout(lire, m === 'problemes' ? 20_000 : 4000);
    }
    lire();
    return () => { fini = true; clearTimeout(attente); };
  });
  /** Dans la boite, le doigt fait defiler la boite : ni page voisine, ni relecture. */
  const sien = (el) => { const f = (e) => e.stopPropagation(); el.addEventListener('touchstart', f, { passive: true }); return () => el.removeEventListener('touchstart', f); };
</script>

<div class="ct">
  <header><Segments nom="Serveur" options={serveurs.map((x) => [x.noeud, x.nom])} valeur={noeud} changer={changerServeur} />
    <Deroulant nom="Choisir un journal" classe="pp quoi" valeur={quoi} options={ici.journaux.map((j) => [j.cle, j.nom])} changer={(v) => (quoi = v)}>{nom}</Deroulant>
    <span class="pousse"></span><Segments nom="Affichage" options={[['direct', 'En direct'], ['problemes', 'Problèmes du jour']]} valeur={mode} changer={(v) => (mode = v)} />
    {#if mode === 'direct'}<button type="button" class="pp" aria-pressed={pause} onclick={() => (pause = !pause)}>Pause</button>{/if}
    <input class="champ" type="search" placeholder="Filtrer" aria-label="Filtrer les lignes" bind:value={q} /></header>
  {#if erreur}<p class="err" role="alert">{erreur}</p>{/if}
  {#if mode === 'direct'}
    <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
    <div class="boite" role="log" aria-live="off" aria-label="Journal : {nom}, {ici.nom}" tabindex="0" bind:this={boite} onscroll={() => (suit = boite.scrollHeight - boite.scrollTop - boite.clientHeight < 40)} {@attach sien}>{#if lignes}{#each L as l, i (i)}<p class={l.n}>{l.t}</p>{:else}<p>{t ? 'Aucune ligne avec ce mot.' : 'Rien d’écrit depuis minuit.'}</p>{/each}{:else if !erreur}<p>Lecture…</p>{/if}</div>
  {:else if groupes}<ul>{#each G as g, i (i)}<li class={[g.niveau, { habituel: g.habituel }]}><b>{nombre(g.fois)} ×</b><p>{g.texte}<small>{g.heure ? `dernière fois à ${g.heure}` : ''}{g.habituel ? `${g.heure ? ', ' : ''}habituel, sans effet` : ''}</small></p></li>{:else}<li><p>{t ? 'Rien avec ce mot.' : 'Aucun problème depuis minuit.'}</p></li>{/each}</ul>
  {:else if !erreur}<p class="err">Lecture…</p>{/if}
</div>

<style>
  .pousse { margin-left: auto; } .err { padding: 4px var(--bord) 20px; color: var(--e2); } header :global(.quoi) { background: var(--leve); color: var(--encre); }
  .boite { height: 62vh; overflow: auto; overscroll-behavior: contain; margin: 0 14px 14px; padding: 14px 16px; border-radius: 14px; background: var(--fond); font: 15px/1.55 ui-monospace, 'SF Mono', Menlo, Consolas, 'DejaVu Sans Mono', monospace; scrollbar-width: thin; outline-offset: -2px; } .boite p { color: var(--e2); white-space: pre-wrap; overflow-wrap: anywhere; } .boite .erreur { color: var(--rouge); } .boite .avis { color: var(--ambre); }
  ul { list-style: none; margin: 0; padding: 0 var(--bord) 16px; } li { display: grid; grid-template-columns: 76px minmax(0, 1fr); gap: 14px; padding: 11px 0; border-top: 1px solid var(--trait); } li:first-child { border: 0; } li b { color: var(--ambre); white-space: nowrap; } .erreur b { color: var(--rouge); } li p { overflow-wrap: anywhere; } li small { display: block; } .habituel b, .habituel p { color: var(--e3); font-weight: 400; }
  @media (max-width: 900px) { .pousse { display: none; } .boite { margin: 0 8px 8px; padding: 12px; height: 60vh; } ul { padding: 0 14px 12px; } li { grid-template-columns: 60px minmax(0, 1fr); } }
</style>
