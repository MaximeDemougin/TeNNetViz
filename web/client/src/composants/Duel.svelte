<script>
  // Les stats du match, face a face. Mon joueur a gauche ; la barre part du milieu,
  // la plus longue a fait le mieux, et son chiffre ressort.
  import { nombre } from '../lib/format.js';
  let { stats, noms, inverse = false } = $props();
  // On compare ce qui s'affiche : « 63 % » contre « 63 % », personne ne gagne.
  const rond = (s, v) => (s.pct ? Math.round(v) : v);
  const L = $derived(stats.map((s) => { const [a, b] = (inverse ? [s.b, s.a] : [s.a, s.b]).map((v) => rond(s, v)), sur = s.sur && (inverse ? [...s.sur].reverse() : s.sur), haut = s.pct ? 100 : Math.max(a, b, 1); return { nom: s.nom, v: [a, b], part: [(a / haut) * 100, (b / haut) * 100], mieux: a === b ? -1 : (a > b) !== !!s.bas ? 0 : 1, dire: (i) => (sur ? `${[a, b][i]}/${sur[i]}` : s.pct ? `${nombre([a, b][i])} %` : nombre([a, b][i])) }; }));
</script>

<div class="noms"><b>{noms[0]}</b><span>{noms[1]}</span></div>
<dl>{#each L as s, k (s.nom)}<div style:--k={k}><dt>{s.nom}</dt>{#each [0, 1] as i (i)}<dd class={[i ? 'eux' : 'nous', { mieux: s.mieux === i }]}><b class="tab">{s.dire(i)}</b><i><em style:width="{s.part[i]}%"></em></i></dd>{/each}</div>{/each}</dl>

<style>
  .noms { display: flex; justify-content: space-between; gap: 16px; padding-bottom: 10px; } .noms > * { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-weight: 600; } .noms b { color: var(--c); } .noms span { color: var(--e2); }
  dl { display: grid; gap: 13px; } dl div { display: grid; grid-template: auto auto / 1fr 1fr; column-gap: 6px; row-gap: 6px; position: relative; } dt { position: absolute; inset: 0 60px auto; text-align: center; color: var(--e2); } dd { display: contents; } dd b { font-weight: 500; color: var(--e2); grid-row: 1; } .eux b { text-align: right; } .mieux b { color: var(--encre); font-weight: 700; }
  i { grid-row: 2; height: 9px; background: var(--voile1); display: flex; overflow: hidden; } .nous i { justify-content: flex-end; border-radius: 9px 0 0 9px; } .eux i { border-radius: 0 9px 9px 0; } em { background: var(--c); transform-origin: right; animation: pousser 0.7s calc(var(--k) * 55ms) var(--souple) both; } .eux em { background: var(--e3); transform-origin: left; } .nous em { border-radius: 9px 0 0 9px; } .eux em { border-radius: 0 9px 9px 0; }
  .nous:not(.mieux) em, .eux:not(.mieux) em { opacity: 0.55; } @keyframes pousser { from { transform: scaleX(0); } }
</style>
