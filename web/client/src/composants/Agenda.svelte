<script>
  // Les paris en cours, dans l'ordre ou ils se jouent. La barre dit le marche :
  // ce qu'on risque (plein), ce qu'on peut gagner (hachure), a la meme echelle.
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
      <svelte:element this={l.p.lien ? 'a' : 'div'} class="ligne" href={l.p.lien} target={l.p.lien ? '_blank' : undefined} rel={l.p.lien ? 'noopener noreferrer' : undefined}>
        <span class={['heure', { commence: l.p.commence }]}>{l.p.commence ? 'commencé' : l.p.quand ? heure(lire(l.p.quand)) : '—'}</span>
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
  .tete { display: flex; justify-content: space-between; align-items: flex-start; gap: 20px; margin-bottom: 14px; }
  h2 { margin: 0; } dl { display: flex; gap: 30px; text-align: right; } dt { color: var(--encre2); } dd { font-weight: 700; font-size: 1.22rem; font-variant-numeric: tabular-nums; }
  .ligne { display: grid; grid-template-columns: 5.6rem minmax(0, 1fr) 4rem minmax(0, 1.15fr); align-items: center; column-gap: 18px; min-height: 54px; padding: 6px 12px; margin: 0 -12px; border-radius: var(--rond); text-decoration: none; transition: background 0.15s; }
  li + li { border-top: 1px solid var(--trait); } .maintenant + li, li.maintenant, li.jour, .jour + li { border-top: 0; }
  .ligne:hover, .ligne:focus-visible { background: var(--creux); }
  .heure { color: var(--encre2); font-variant-numeric: tabular-nums; } .commence { color: var(--encre); font-weight: 700; }
  .qui b, .qui span { display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; line-height: 1.25; } .qui b { font-weight: 700; } .qui span { color: var(--encre2); font-size: 0.95rem; }
  .cote { font-size: 1.75rem; text-align: right; }
  .barre { display: grid; grid-template-columns: 3.4rem minmax(0, 1fr); align-items: center; gap: 10px; }
  .mise { text-align: right; color: var(--encre2); font-variant-numeric: tabular-nums; }
  .piste { display: flex; align-items: center; height: 14px; padding-right: 4.6rem; }
  i { display: block; height: 100%; flex: none; }
  .risque { background: var(--encre2); border-radius: 3px 0 0 3px; }
  /* `.gain` hache tant qu'il n'est qu'une possibilite ; plein quand on le vise. */
  .piste .gain { background: repeating-linear-gradient(135deg, var(--neutre) 0 2px, transparent 2px 6px); box-shadow: inset 0 0 0 1px var(--neutre); border-radius: 0 3px 3px 0; }
  .ligne:hover .gain, .ligne:focus-visible .gain { background: var(--vert); box-shadow: none; }
  .possible { margin-left: 9px; font-weight: 600; font-variant-numeric: tabular-nums; white-space: nowrap; } .ligne:hover .possible { color: var(--vert); }
  .maintenant { display: flex; align-items: center; gap: 12px; margin: 3px 0; color: var(--encre); font-weight: 700; font-variant-numeric: tabular-nums; } .maintenant::after { content: ''; flex: 1; height: 2px; background: var(--encre); }
  .maintenant span { width: 5.6rem; margin-right: -12px; }
  .jour { font-weight: 700; padding: 18px 0 6px; }
  .suite { margin-top: 12px; border: 0; background: var(--creux); border-radius: var(--rond); min-height: 44px; padding: 0 18px; font-weight: 600; } .suite:hover { background: var(--trait); }
  @media (max-width: 720px) { .ligne { grid-template-columns: 4.9rem minmax(0, 1fr) auto; column-gap: 10px; row-gap: 6px; padding: 11px 12px; } .heure { font-size: 0.95rem; align-self: start; padding-top: 1px; } .barre { grid-column: 1 / -1; grid-template-columns: 4.9rem minmax(0, 1fr); } .mise { text-align: left; } .maintenant span { width: 4.9rem; margin-right: -2px; } dl { gap: 18px; } }
</style>
