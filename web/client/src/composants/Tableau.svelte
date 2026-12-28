<script>
  // Un tableau qui se trie, se clique et se deroule par paquets.
  // colonnes : { cle, nom, val(o), ecrire(o), ton?(o), gauche?, fort?, sous?(o), large? (cachee au telephone), moyen? (cachee sous 1560 px), special? }
  import { pluriel } from '../lib/format.js';
  let { colonnes, lignes, cle, clic = null, choisi = () => false, tri = $bindable(null), pas = 40, vide = 'Rien à montrer.', special = null, titre = '', teinter = () => '' } = $props();
  let n = $state.raw(40);
  $effect.pre(() => { lignes; tri; n = pas; });
  const triees = $derived.by(() => {
    const c = tri && colonnes.find((x) => x.cle === tri[0]);
    if (!c) return lignes;
    return lignes.map((o, i) => [c.val(o), i, o]).sort(([a, i], [b, j]) => (a === null || a === undefined ? (b === null || b === undefined ? i - j : 1) : b === null || b === undefined ? -1 : a < b ? -tri[1] : a > b ? tri[1] : i - j)).map((x) => x[2]);
  });
  const trier = (c) => (tri = tri?.[0] === c.cle ? [c.cle, -tri[1]] : [c.cle, c.gauche ? 1 : -1]);
  const touche = (e, o) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); clic(o); } };
</script>

{#if lignes.length}
  <div class="cadre">
    <table>
      {#if titre}<caption class="cache">{titre}</caption>{/if}
      <thead><tr>{#each colonnes as c (c.cle)}<th class={{ gauche: c.gauche, large: c.large, moyen: c.moyen }} aria-sort={tri?.[0] === c.cle ? (tri[1] > 0 ? 'ascending' : 'descending') : undefined}>
        {#if c.val}<button type="button" onclick={() => trier(c)}>{c.nom}<i aria-hidden="true">{tri?.[0] === c.cle ? (tri[1] > 0 ? '↑' : '↓') : ''}</i></button>{:else}<span>{c.nom}</span>{/if}</th>{/each}</tr></thead>
      <tbody>
        {#each triees.slice(0, n) as o (cle(o))}
          <tr class={[teinter(o), { clic }]} aria-selected={clic ? choisi(o) : undefined} tabindex={clic ? 0 : undefined} onclick={clic ? () => clic(o) : undefined} onkeydown={clic ? (e) => touche(e, o) : undefined}>
            {#each colonnes as c (c.cle)}<td class={[c.ton?.(o), { gauche: c.gauche, large: c.large, moyen: c.moyen, fort: c.fort }]}>{#if c.special}{@render special(c, o)}{:else}{c.ecrire(o)}{#if c.sous}{' '}<small class={{ large: c.sousLarge }}>{c.sous(o)}</small>{/if}{/if}</td>{/each}
          </tr>
        {/each}
      </tbody>
    </table>
  </div>
  {#if triees.length > n}<p class="suite"><button type="button" class="bt" onclick={() => (n += pas)}>En voir {Math.min(pas, triees.length - n)} de plus</button><span>{pluriel(triees.length, 'ligne')} en tout</span></p>{/if}
{:else}<p class="vide">{vide}</p>{/if}

<style>
  .cadre { border: 1px solid var(--trait); border-radius: 10px; overflow: auto; } table { border-collapse: collapse; width: 100%; }
  th { font-weight: 400; color: var(--e2); font-size: 15px; text-align: right; padding: 0; } th button, th span { display: block; width: 100%; line-height: 36px; padding: 0 12px; text-align: inherit; white-space: nowrap; } th button:hover, th[aria-sort] { color: #fff; } i { display: inline-block; font-style: normal; width: 0.8em; text-align: right; }
  td { height: 37px; padding: 0 12px; text-align: right; border-top: 1px solid var(--trait); white-space: nowrap; max-width: 330px; overflow: hidden; text-overflow: ellipsis; }
  td + td, th + th { border-left: 1px solid rgb(255 255 255 / 0.045); } .gauche { text-align: left; } .fort { font-weight: 600; }
  tr.clic { cursor: pointer; } tr.clic:hover { background: var(--leve); } tr[aria-selected='true'] { background: rgb(50 178 150 / 0.14); } tr:focus-visible { outline-offset: -2px; }
  .suite { display: flex; align-items: center; gap: 14px; margin-top: 12px; color: var(--e2); }
  @media (max-width: 1560px) { .moyen { display: none; } }
  @media (max-width: 900px) { td { height: 44px; padding: 0 9px; max-width: 44vw; } th button, th span { line-height: 42px; padding: 0 9px; } .large { display: none; } }
</style>
