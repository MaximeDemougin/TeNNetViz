<script>
  // Un tableau serre : il se trie, se clique, se groupe, et continue tout seul.
  // colonnes : { cle, nom, val?(o), ecrire(o), ton?(o), gauche?, fort?, classe? ('large' : cachee au telephone, 'moyen' : cachee quand c'est serre), dessin? }
  import Suite from './Suite.svelte';
  let { colonnes, lignes, cle, clic = null, choisi = () => false, pas = 40, vide = 'Rien à montrer.', dessin = null, groupe = null, entete = null, titre = '', teinter = () => '', tri = $bindable(null) } = $props();
  let n = $state(40);
  $effect.pre(() => { lignes; tri; n = pas; });
  const absent = (v) => v === null || v === undefined || Number.isNaN(v);
  const L = $derived.by(() => {
    const c = tri && colonnes.find((x) => x.cle === tri[0]);
    return c ? lignes.map((o, i) => [c.val(o), i, o]).sort(([a, i], [b, j]) => (absent(a) ? (absent(b) ? i - j : 1) : absent(b) ? -1 : a < b ? -tri[1] : a > b ? tri[1] : i - j)).map((x) => x[2]) : lignes;
  });
  const trier = (c) => { const sens = c.gauche ? 1 : -1; tri = tri?.[0] !== c.cle ? [c.cle, sens] : tri[1] === sens ? [c.cle, -sens] : null; };
  const touche = (e, o) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); clic(o); } };
</script>

{#if lignes.length}
  <div class="cadre"><table>
    {#if titre}<caption class="cache">{titre}</caption>{/if}
    <thead><tr>{#each colonnes as c (c.cle)}<th class={[c.classe, { gauche: c.gauche }]} aria-sort={tri?.[0] === c.cle ? (tri[1] > 0 ? 'ascending' : 'descending') : undefined}>{#if c.val}<button type="button" onclick={() => trier(c)}>{c.nom}</button>{:else}{c.nom}{/if}</th>{/each}</tr></thead>
    <tbody>{#each L.slice(0, n) as o, i (cle(o))}
      {#if groupe && !tri && (i === 0 || groupe(o) !== groupe(L[i - 1]))}<tr class="gr"><td colspan={colonnes.length}>{@render entete(o)}</td></tr>{/if}
      <tr class={[teinter(o), { clic, choisi: choisi(o) }]} aria-selected={clic ? choisi(o) : undefined} tabindex={clic ? 0 : undefined} onclick={clic ? () => clic(o) : undefined} onkeydown={clic ? (e) => touche(e, o) : undefined}>
        {#each colonnes as c (c.cle)}<td class={[c.ton?.(o), c.classe, { gauche: c.gauche, fort: c.fort }]}>{#if c.dessin}{@render dessin(c.cle, o)}{:else}{c.ecrire(o)}{/if}</td>{/each}</tr>
    {/each}</tbody></table></div>
  <Suite reste={L.length - n} plus={() => (n += pas)} />
{:else}<p class="rien">{vide}</p>{/if}

<style>
  .cadre { overflow-x: auto; scrollbar-width: thin; } table { width: 100%; border-collapse: collapse; } th { padding: 0 10px; height: 32px; text-align: right; font-size: 13px; font-weight: 600; color: var(--e3); white-space: nowrap; } th button { height: 32px; font-weight: 600; } th button:hover, th[aria-sort] { color: var(--encre); } th[aria-sort] button::after { content: ' ↓'; } th[aria-sort='ascending'] button::after { content: ' ↑'; }
  td { height: 43px; padding: 0 10px; text-align: right; font-weight: 600; border-top: 1px solid #20242d; white-space: nowrap; max-width: 260px; overflow: hidden; text-overflow: ellipsis; } .gauche { text-align: left; } td.fort { font-weight: 700; } th:first-child, td:first-child { padding-left: 18px; } th:last-child, td:last-child { padding-right: 18px; }
  .clic { cursor: pointer; transition: background 0.2s; } .clic:hover { background: #1d212a; } .choisi { background: #1f232c; } tr:focus-visible { outline-offset: -2px; } .gr td, .gr td:first-child, .gr td:last-child { height: auto; padding: 0; max-width: none; border-top: 1px solid var(--trait); } .rien { padding: 16px 18px; color: var(--e2); border-top: 1px solid var(--trait); }
  @media (max-width: 1560px) { .serre { display: none; } } @media (max-width: 1360px) { .moyen { display: none; } } @media (max-width: 900px) { .large, .moyen, .serre { display: none; } td, th { padding: 0 7px; max-width: 46vw; } td { height: 50px; } th button { height: 40px; } tr:not(.gr) > :first-child { padding-left: 14px; } tr:not(.gr) > :last-child { padding-right: 14px; } }
</style>
