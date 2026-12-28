<script>
  // Les paris en cours, dans l'ordre ou ils se jouent. La barre dit le marche :
  // ce qu'on risque (plein), ce qu'on peut gagner (hachure), a la meme echelle.
  import Etiquette from './Etiquette.svelte';
  import { argent, cote, heure, jour, lire, pluriel } from '../lib/format.js';

  let { paris, unites, maintenant, max = 10 } = $props();
  let tout = $state(false);
  const montres = $derived(tout ? paris : paris.slice(0, max));
  const large = $derived(Math.max(...paris.map((p) => p.mise + p.possible), 0.01));
  const engage = $derived(paris.reduce((s, p) => s + p.mise, 0)), possible = $derived(paris.reduce((s, p) => s + p.possible, 0));
  const ecart = (iso) => Math.round((Date.parse(iso.slice(0, 10)) - Date.parse(maintenant.slice(0, 10))) / 864e5);
  const nomDuJour = (iso) => { const e = ecart(iso); return e === 1 ? 'Demain' : e > 1 ? jour(lire(iso)) : ''; };
  // Un titre quand le jour change ; le trait « maintenant » avant le premier a venir.
  const lignes = $derived(montres.map((p, i) => {
    const avant = montres[i - 1];
    return { p, maintenant: !p.commence && (i === 0 || avant.commence),
      jour: p.quand && !p.commence && (!avant || avant.commence || !avant.quand || avant.quand.slice(0, 10) !== p.quand.slice(0, 10)) ? nomDuJour(p.quand) : '' };
  }));
</script>

<div class="tete">
  <h2>En jeu</h2>
  <dl><div><dt>Engagé</dt><dd>{argent(engage, unites)}</dd></div><div><dt>Si tout passe</dt><dd>{argent(possible, unites, true)}</dd></div></dl>
</div>
<ol>
  {#each lignes as l (l.p.id)}
    {@render repere(l)}
    <li>
      <svelte:element this={l.p.lien ? 'a' : 'div'} class="ligne" data-circuit={l.p.circuit} href={l.p.lien} target={l.p.lien ? '_blank' : undefined} rel={l.p.lien ? 'noopener noreferrer' : undefined}>
        <span class={['heure', { commence: l.p.commence }]}>{l.p.commence ? 'commencé' : l.p.quand ? heure(lire(l.p.quand)) : '—'}</span>
        <span class="quoi"><Etiquette circuit={l.p.circuit} /></span>
        <span class="qui"><b>{l.p.joueur}</b><span>{l.p.adverse}</span></span>
        <span class="chiffre cote"><span class="cache">cote </span>{cote(l.p.cote)}</span>
        <span class="barre"><span class="mise">{argent(l.p.mise, unites)}</span>
          <span class="piste"><i class="risque" style:width="{(l.p.mise / large) * 100}%"></i><i class="gain" style:width="{(l.p.possible / large) * 100}%"></i><span class="possible"><span class="cache">, gain possible </span>{argent(l.p.possible, unites, true)}</span></span></span>
      </svelte:element>
    </li>
  {/each}
</ol>
{#if paris.length > max}<button type="button" class="suite" onclick={() => (tout = !tout)}>{tout ? 'En montrer moins' : `Voir ${pluriel(paris.length - max, 'autre')}`}</button>{/if}

{#snippet repere(l)}
  {#if l.maintenant}<li class="maintenant"><span>{heure(lire(maintenant))}</span></li>{/if}
  {#if l.jour}<li class="jour">{l.jour}</li>{/if}
{/snippet}

<style>
  .tete { display: flex; justify-content: space-between; align-items: flex-end; gap: 20px; margin-bottom: 12px; }
  h2 { margin: 0; } dl { display: flex; gap: 28px; text-align: right; } dt { color: var(--encre2); font-size: 0.95rem; } dd { font-size: 1.15rem; font-variant-numeric: tabular-nums; }
  li + li { border-top: 1px solid color-mix(in srgb, var(--trait) 60%, transparent); } li.maintenant, li.maintenant + li, li.jour, li.jour + li { border-top: 0; }
  .ligne { display: grid; grid-template-columns: 5.2rem 4.9rem minmax(0, 1fr) 3.4rem minmax(0, 1.05fr); align-items: center; column-gap: 14px; min-height: 58px; padding: 7px 14px; margin: 0 -14px; border-radius: 12px; text-decoration: none; transition: background 0.2s; }
  .ligne:hover, .ligne:focus-visible { background: color-mix(in srgb, var(--teinte) 9%, var(--fond)); }
  .heure { color: var(--encre2); font-variant-numeric: tabular-nums; } .commence { color: var(--teinte); }
  .qui b, .qui span { display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; line-height: 1.3; } .qui span { color: var(--encre2); font-size: 0.95rem; }
  .cote { font-size: 1.15rem; text-align: right; }
  .barre { display: grid; grid-template-columns: 3rem minmax(0, 1fr); align-items: center; gap: 12px; }
  .mise { text-align: right; color: var(--encre2); font-variant-numeric: tabular-nums; }
  .piste { display: flex; align-items: center; height: 4px; padding-right: 4.2rem; }
  i { display: block; height: 100%; flex: none; }
  .risque { background: var(--plein); border-radius: 2px 0 0 2px; }
  .piste .gain { background: color-mix(in srgb, var(--plein) 34%, transparent); border-radius: 0 2px 2px 0; transition: background 0.2s; }
  .ligne:hover .piste .gain, .ligne:focus-visible .piste .gain { background: color-mix(in srgb, var(--plein) 60%, transparent); }
  .possible { margin-left: 10px; font-weight: 500; font-variant-numeric: tabular-nums; white-space: nowrap; }
  .maintenant { display: flex; align-items: center; gap: 12px; margin: 2px 0; font-weight: 500; font-variant-numeric: tabular-nums; } .maintenant::after { content: ''; flex: 1; height: 1px; background: var(--encre); }
  .jour { color: var(--encre2); padding: 18px 0 4px; }
  .suite { margin-top: 8px; border: 0; background: none; padding: 0; min-height: 44px; color: var(--encre2); } .suite:hover { color: var(--encre); }
  @media (max-width: 720px) { .ligne { grid-template-columns: auto minmax(0, 1fr) auto; column-gap: 12px; row-gap: 7px; padding: 13px 14px; } .heure { order: 2; text-align: right; } .quoi { order: 1; } .cote { order: 5; } .qui { order: 4; grid-column: 1 / 3; } .barre { order: 6; grid-column: 1 / -1; grid-template-columns: 2.7rem minmax(0, 1fr); } .heure { grid-column: 2 / -1; } .mise { text-align: left; } dl { gap: 18px; } }
</style>
