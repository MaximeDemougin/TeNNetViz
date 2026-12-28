<script>
  // Le carnet OrbitX d'un match : trois prix de chaque cote. En couleur, le
  // meilleur ; a droite, ce que rapporterait un lay.
  import Note from './Note.svelte';
  import Tournoi from './Tournoi.svelte';
  import { etat } from '../lib/etat.svelte.js';
  import { cote, instant, nombre, quand } from '../lib/format.js';
  let { m, minimum } = $props();
  const taille = (v) => (!v ? '' : v >= 1000 ? `${nombre(v / 1000, 1)} k` : nombre(v));
</script>

<article class="ct {m.circuit}"><Tournoi nom={m.tournoi} circuit={m.circuit}><span class="q">{m.commence ? 'commencé' : quand(instant(m.quand), etat.maintenant)}</span></Tournoi>
  <div class="g tab"><p class="t"><span></span><span class="loin"></span><span class="loin"></span><span>back</span><span>lay</span><span class="loin"></span><span class="loin"></span><span>si lay</span></p>
    {#each [m.a, m.b] as c, i (i)}<p><b class="n">{c.nom}</b>{#each [2, 1, 0] as k (k)}<span class={['x', 'back', { loin: k, bon: !k }]}>{cote(c.back[k][0])}<small>{taille(c.back[k][1])}</small></span>{/each}{#each [0, 1, 2] as k (k)}<span class={['x', 'lay', { loin: k, bon: !k }]}>{cote(c.lay[k][0])}<small>{taille(c.lay[k][1])}</small></span>{/each}<span class="ev"><Note v={c.avantage} vert={minimum} /></span></p>{/each}</div>
  <p class="pied"><span>juste {cote(m.a.juste)} et {cote(m.b.juste)}</span><span>{m.maj ? `lu à ${m.maj.slice(11, 19)}` : ''}{#if m.lien}, <a href={m.lien} target="_blank" rel="noopener noreferrer">OrbitX</a>{/if}</span></p></article>

<style>
  .q { color: var(--e2); font-size: 14px; } .g { padding: 2px 14px 0 18px; display: grid; gap: 5px; } .g p { display: grid; grid-template-columns: minmax(0, 1fr) repeat(6, 47px) 66px; gap: 4px; align-items: center; } .t { color: var(--e3); font-size: 13px; font-weight: 600; text-align: center; } .n { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } .x { height: 42px; border-radius: 8px; display: grid; align-content: center; justify-items: center; font-weight: 600; font-size: 14.500px; line-height: 1.2; background: var(--leve); color: var(--e2); } .x small { font-size: 11.500px; font-weight: 500; min-height: 13px; } .bon.back { background: rgb(91 155 250 / 0.24); color: #bcd7fe; font-weight: 700; } .bon.lay { background: rgb(236 95 165 / 0.22); color: #f9bfda; font-weight: 700; } .bon small { color: inherit; opacity: 0.8; } .ev { text-align: right; } .pied { display: flex; justify-content: space-between; gap: 10px; color: var(--e2); font-size: 13.500px; padding: 9px 18px 13px; } a { color: var(--encre); }
  @media (max-width: 1360px) { .loin { display: none !important; } .g p { grid-template-columns: minmax(0, 1fr) 54px 54px 70px; } } @media (max-width: 900px) { .g, .pied { padding-inline: 14px; } }
</style>
