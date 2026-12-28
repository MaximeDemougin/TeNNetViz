<script>
  // Le carnet OrbitX d'un match : le meilleur prix de chaque cote, et ce que
  // rapporterait un lay. Les prix suivants viennent si on les demande.
  import Note from './Note.svelte';
  import Tournoi from './Tournoi.svelte';
  import { survol } from '../lib/bulle.svelte.js';
  import { etat } from '../lib/etat.svelte.js';
  import { cote, instant, nombre, quand } from '../lib/format.js';
  let { m, minimum, fond = false } = $props();
  const taille = (v) => (!v ? '' : v >= 1000 ? `${nombre(v / 1000, 1)} k` : nombre(v)), dire = (c) => ({ classe: m.circuit, titre: c.nom, sous: `lu à ${m.maj?.slice(11, 19) ?? '—'}`, lignes: [['Prédiction', cote(c.juste)], ['À prendre au back', `${taille(c.back[0][1])} €`], ['À prendre au lay', `${taille(c.lay[0][1])} €`]] });
</script>

<article class="ct {m.circuit}"><Tournoi nom={m.tournoi} circuit={m.circuit}><span class="q">{m.commence ? 'commencé' : quand(instant(m.quand), etat.maintenant)}</span></Tournoi>
  <div class={['g', 'tab', { fond }]}>{#each [m.a, m.b] as c, i (i)}<p {@attach survol(() => (etat.unites ? null : dire(c)), null, null, 'dessus')}><b class="n">{c.nom}</b>{#if fond}{#each [2, 1] as k (k)}<span class="x loin">{cote(c.back[k][0])}</span>{/each}{/if}<span class="x back">{cote(c.back[0][0])}</span><span class="x lay">{cote(c.lay[0][0])}</span>{#if fond}{#each [1, 2] as k (k)}<span class="x loin">{cote(c.lay[k][0])}</span>{/each}{/if}<span class="ev"><Note v={c.avantage} vert={minimum} offre /></span></p>{/each}</div>
  {#if m.lien}<a href={m.lien} target="_blank" rel="noopener noreferrer">Ouvrir sur OrbitX</a>{/if}</article>

<style>
  article { padding: 4px 12px 14px; transition: translate 0.4s var(--souple), box-shadow 0.3s; } @media (hover: hover) { article:hover { translate: 0 -3px; box-shadow: var(--ombre1); } } .q { color: var(--e2); } .g { display: grid; gap: 2px; } p { display: grid; grid-template-columns: minmax(0, 1fr) 62px 62px 84px; gap: 6px; align-items: center; padding: 5px 12px; border-radius: 14px; transition: background 0.2s; } p:hover { background: var(--survol); } .fond p { grid-template-columns: minmax(0, 1fr) repeat(6, 50px) 80px; } .n { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-weight: 500; }
  .x { height: 38px; border-radius: 9px; display: grid; place-items: center; font-weight: 600; } .loin { font-weight: 400; color: var(--e3); } .back { background: color-mix(in srgb, var(--bleu) 15%, transparent); color: var(--bleu-clair); } .lay { background: color-mix(in srgb, var(--lay) 15%, transparent); color: var(--lay); } .ev { text-align: right; } a { display: inline-block; padding: 8px 12px 0; color: var(--e2); }
  @media (max-width: 900px) { .loin { display: none; } .fond p, p { grid-template-columns: minmax(0, 1fr) 56px 56px 78px; padding: 5px 8px; } }
</style>
