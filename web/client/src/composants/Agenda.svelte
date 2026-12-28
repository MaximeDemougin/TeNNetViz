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
  .tete { display: flex; justify-content: space-between; align-items: flex-end; gap: 20px; margin-bottom: 18px; }
  h2 { margin: 0; } dl { display: flex; gap: 28px; text-align: right; } dt { color: var(--encre2); font-size: 0.95rem; } dd { font-weight: 800; font-size: 1.25rem; font-variant-numeric: tabular-nums; }
  ol { display: grid; gap: 8px; }
  .ligne { display: grid; grid-template-columns: 5.4rem 4.9rem minmax(0, 1fr) 3.6rem minmax(0, 1.05fr); align-items: center; column-gap: 14px; min-height: 62px; padding: 8px 18px; border-radius: 20px; background: var(--plan); text-decoration: none; transition: background 0.2s, transform 0.2s cubic-bezier(0.3, 1.5, 0.5, 1); }
  .ligne:hover, .ligne:focus-visible { background: color-mix(in srgb, var(--teinte) 16%, var(--plan)); transform: translateX(4px); }
  .heure { font-weight: 600; font-variant-numeric: tabular-nums; } .commence { color: var(--teinte); font-weight: 800; }
  .qui b, .qui span { display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; line-height: 1.25; } .qui b { font-weight: 700; font-size: 1.08rem; } .qui span { color: var(--encre2); }
  .cote { font-size: 1.32rem; text-align: right; }
  .barre { display: grid; grid-template-columns: 3rem minmax(0, 1fr); align-items: center; gap: 10px; }
  .mise { text-align: right; color: var(--encre2); font-variant-numeric: tabular-nums; }
  .piste { display: flex; align-items: center; height: 16px; padding-right: 4.2rem; }
  i { display: block; height: 100%; flex: none; }
  .risque { background: var(--plein); border-radius: 99px 0 0 99px; }
  .piste .gain { background: color-mix(in srgb, var(--plein) 32%, transparent); border-radius: 0 99px 99px 0; transition: background 0.2s; }
  .ligne:hover .piste .gain, .ligne:focus-visible .piste .gain { background: color-mix(in srgb, var(--plein) 60%, transparent); }
  .possible { margin-left: 9px; font-weight: 700; font-variant-numeric: tabular-nums; white-space: nowrap; }
  .maintenant { display: flex; align-items: center; margin: 4px 0; font-weight: 800; font-variant-numeric: tabular-nums; } .maintenant span { background: var(--encre); color: var(--fond); padding: 3px 12px; border-radius: 99px; } .maintenant::after { content: ''; flex: 1; height: 3px; border-radius: 0 3px 3px 0; background: var(--encre); }
  .jour { font-weight: 800; font-size: 1.1rem; padding: 12px 0 2px; }
  .suite { margin-top: 14px; border: 0; background: var(--creux); border-radius: 99px; min-height: 46px; padding: 0 22px; font-weight: 700; } .suite:hover { background: var(--trait); }
  @media (max-width: 720px) { .ligne { grid-template-columns: auto minmax(0, 1fr) auto; column-gap: 12px; row-gap: 8px; padding: 13px 16px; } .heure { order: 2; text-align: right; } .quoi { order: 1; } .cote { order: 5; } .qui { order: 4; grid-column: 1 / 3; } .barre { order: 6; grid-column: 1 / -1; grid-template-columns: 2.7rem minmax(0, 1fr); } .heure { grid-column: 2 / -1; } .mise { text-align: left; } dl { gap: 18px; } }
</style>
