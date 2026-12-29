<script>
  // Un tableau qui respire. Au repos, l'essentiel ; au survol, la ligne s'eclaire,
  // les autres s'effacent, et la bulle dit les colonnes cachees. « Tout voir » les ouvre.
  // colonnes : { cle, nom, val?(o), ecrire(o), ton?(o), gauche?, fort?, dessin?, plus? (cachee au repos), large? (cachee au telephone) }
  import Icone from './Icone.svelte';
  import Suite from './Suite.svelte';
  import { survol } from '../lib/bulle.svelte.js';
  import { etat } from '../lib/etat.svelte.js';
  import { garder, lireGarde } from '../lib/garde.js';
  let { colonnes, lignes, cle, clic = null, choisi = () => false, pas = 40, auto = true, vide = 'Rien à montrer.', dessin = null, groupe = null, entete = null, titre = '', nom = 'table', teinter = () => '', bulle = null, entrer = null, sortir = null, tri = $bindable(null) } = $props();
  let n = $state(40), tout = $state(false);
  $effect.pre(() => { tout = lireGarde(`tout-${nom}`) === '1'; });
  // On repart du haut au tri et au filtre ; un pari qui se regle, lui, ne replie rien.
  $effect.pre(() => { etat.f; etat.saison; tri; n = pas; });
  const C = $derived(colonnes.filter((c) => tout || !c.plus)), cachees = $derived(colonnes.filter((c) => c.plus)), absent = (v) => v === null || v === undefined || Number.isNaN(v);
  const L = $derived.by(() => {
    const c = tri && colonnes.find((x) => x.cle === tri[0]);
    return c ? lignes.map((o, i) => [c.val(o), i, o]).sort(([a, i], [b, j]) => (absent(a) ? (absent(b) ? i - j : 1) : absent(b) ? -1 : a < b ? -tri[1] : a > b ? tri[1] : i - j)).map((x) => x[2]) : lignes;
  });
  const trier = (c) => { const sens = c.gauche ? 1 : -1; tri = tri?.[0] !== c.cle ? [c.cle, sens] : tri[1] === sens ? [c.cle, -sens] : null; };
  const touche = (e, o) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); clic(o); } };
  const dire = (o) => { const l = tout ? [] : cachees.filter((c) => c.ecrire).map((c) => [c.nom, c.ecrire(o), ['v', 'r'].includes(c.ton?.(o)) ? c.ton(o) : '']); return bulle || l.length ? { classe: teinter(o), ...(bulle?.(o) ?? {}), lignes: l } : null; };
  function basculer() { tout = !tout; garder(`tout-${nom}`, tout ? '1' : '0'); }
</script>

{#if lignes.length}
  <div class="cadre"><table class={{ tout }}>
    {#if titre}<caption class="cache">{titre}</caption>{/if}
    <thead><tr>{#each C as c, i (c.cle)}<th class={{ gauche: c.gauche, large: c.large }} aria-sort={tri?.[0] === c.cle ? (tri[1] > 0 ? 'ascending' : 'descending') : undefined}>{#if c.val}<button type="button" onclick={() => trier(c)}>{c.nom}</button>{:else}{c.nom}{/if}{#if cachees.length && i === C.length - 1}<button type="button" class="col" aria-pressed={tout} aria-label={tout ? 'Moins de colonnes' : 'Toutes les colonnes'} onclick={basculer} {@attach survol(() => ({ titre: tout ? 'Moins de colonnes' : 'Toutes les colonnes' }))}><Icone nom={tout ? 'moins' : 'croix'} taille={14} trait={2} /></button>{/if}</th>{/each}</tr></thead>
    <tbody>{#each L.slice(0, n) as o, i (cle(o))}
      {#if groupe && !tri && (i === 0 || groupe(o) !== groupe(L[i - 1]))}<tr class="gr"><td colspan={C.length}>{@render entete(o)}</td></tr>{/if}
      <tr class={[teinter(o), { clic, choisi: choisi(o) }]} aria-selected={clic ? choisi(o) : undefined} tabindex={clic ? 0 : undefined} onclick={clic ? () => clic(o) : undefined} onkeydown={clic ? (e) => touche(e, o) : undefined} {@attach survol(() => dire(o), entrer && (() => entrer(o)), sortir, 'dessus')}>
        {#each C as c (c.cle)}<td class={[c.ton?.(o), { gauche: c.gauche, fort: c.fort, large: c.large }]}>{#if c.dessin}{@render dessin(c.cle, o)}{:else}{c.ecrire(o)}{/if}</td>{/each}</tr>
    {/each}</tbody></table></div>
  <Suite reste={L.length - n} {auto} texte="Voir les {L.length - n} autres" plus={() => (n += auto ? pas : 1e6)} />
{:else}<p class="rien">{vide}</p>{/if}

<style>
  .cadre { overflow-x: auto; scrollbar-width: thin; padding: 0 12px 14px; } table { width: 100%; border-collapse: separate; border-spacing: 0; } th { padding: 0 14px; height: 38px; text-align: right; font-size: 15px; font-weight: 400; color: var(--e3); white-space: nowrap; } th > button:not(.col) { height: 38px; transition: color 0.2s; } th button:hover, th[aria-sort] { color: var(--encre); } th[aria-sort] > button:not(.col)::after { content: ' ↓'; } th[aria-sort='ascending'] > button:not(.col)::after { content: ' ↑'; } .col { width: 26px; height: 26px; margin: 0 -8px 0 8px; display: inline-grid; place-items: center; border-radius: 50%; vertical-align: middle; transition: background 0.2s, rotate 0.4s var(--souple); } .col:hover { background: var(--leve2); rotate: 90deg; }
  td { height: 60px; padding: 0 14px; text-align: right; white-space: nowrap; max-width: 280px; overflow: hidden; text-overflow: ellipsis; transition: background 0.18s, opacity 0.25s; } .gauche { text-align: left; } td.fort { font-weight: 600; } td:first-child { border-radius: 14px 0 0 14px; } td:last-child { border-radius: 0 14px 14px 0; } .tout td, .tout th { padding: 0 9px; }
  .clic { cursor: pointer; } .choisi td { background: var(--choix); } tr:focus-visible { outline-offset: -2px; border-radius: 14px; } .gr td { height: auto; padding: 0; max-width: none; } .rien { padding: 4px var(--bord) 24px; color: var(--e2); }
  @media (hover: hover) { tbody:has(.clic:hover) .clic:not(:hover, .choisi) td { opacity: 0.45; } .clic:hover td { background: var(--survol); } .clic td:first-child { position: relative; } .clic td:first-child::before { content: ''; position: absolute; left: 0; top: 50%; width: 4px; height: 0; border-radius: 5px; background: var(--c, var(--encre)); transition: height 0.3s var(--souple), top 0.3s var(--souple); } .clic:hover td:first-child::before { height: 26px; top: calc(50% - 13px); } }
  @media (max-width: 900px) { .cadre { padding: 0 6px 10px; } .large { display: none; } table.tout .large { display: table-cell; } td, th { padding: 0 7px; max-width: 52vw; } th > button:not(.col) { height: 44px; } .col { width: 40px; height: 40px; margin-right: -9px; } .rien { padding: 0 14px 16px; } }
</style>
