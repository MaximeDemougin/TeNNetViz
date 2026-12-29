<script>
  // Le match, point par point. En haut l'elan : la courbe monte quand mon joueur
  // gagne un point, descend quand il en perd. Dessous, le set choisi, jeu par jeu :
  // un rond par point, en haut les miens, en bas les siens.
  let { recit, noms, inverse = false } = $props();
  const uid = $props.id(), H = 132, M = 20;
  let L = $state(0), choisi = $state(null), vise = $state(null);
  const T = (x) => (x === null ? null : inverse ? 1 - x : x);
  const J = $derived(recit.jeux.map((j) => { const [a, b] = inverse ? [j.avant[1], j.avant[0]] : j.avant, qui = T(j.qui); return { ...j, qui, sert: T(j.sert), points: j.points.map(T), apres: qui === null ? [a, b] : [a + (qui === 0), b + (qui === 1)] }; }));
  const sets = $derived([...new Set(J.map((j) => j.set))].map((n) => ({ n, jeux: J.filter((j) => j.set === n) })).map((s) => ({ ...s, score: s.jeux.at(-1).apres }))), vu = $derived(sets.find((s) => s.n === choisi) ?? sets[0]);
  /** La somme des points, et ou commence chaque jeu. */
  const elan = $derived.by(() => { const c = [0], debuts = []; for (const j of J) { debuts.push(c.length - 1); for (const p of j.points) c.push(c.at(-1) + (p === 0 ? 1 : p === 1 ? -1 : 0)); } return { c, debuts, haut: Math.max(5, ...c.map(Math.abs)) }; });
  const X = $derived((i) => (i / Math.max(1, elan.c.length - 1)) * L), Y = $derived((v) => M + (H - M) / 2 - (v / elan.haut) * ((H - M) / 2 - 4)), zero = $derived(Y(0)), trace = $derived('M' + elan.c.map((v, i) => `${X(i).toFixed(1)} ${Y(v).toFixed(1)}`).join('L')), aire = $derived(`${trace}L${L} ${zero}L0 ${zero}Z`);
  const fins = $derived(J.map((j, i) => (elan.debuts[i + 1] ?? elan.c.length - 1))), S = $derived(sets.map((s) => { const i = J.indexOf(s.jeux[0]), k = J.indexOf(s.jeux.at(-1)); return { ...s, x: X(elan.debuts[i]), fin: X(fins[k]) }; }));
  function viser(e) { const r = e.currentTarget.getBoundingClientRect(), i = ((e.clientX - r.left) / r.width) * (elan.c.length - 1), k = elan.debuts.findLastIndex((d) => d <= i); vise = Math.max(0, k); choisi = J[vise].set; }
  const dire = (j) => `${j.apres[0]}-${j.apres[1]}${j.decisif ? ', jeu décisif' : j.break ? `, break de ${noms[j.qui]}` : j.sert !== null ? `, ${noms[j.sert]} au service` : ''}, ${j.points.filter((p) => p === 0).length} points à ${j.points.filter((p) => p === 1).length}`;
</script>

<div class="elan" bind:clientWidth={L}>{#if L}<svg data-geste width={L} height={H} role="img" aria-label="L’élan du match : {S.map((s) => s.score.join('-')).join(', ')}" onpointermove={viser} onpointerdown={viser} onpointerleave={() => (vise = null)}>
  <clipPath id="{uid}h"><rect width={L} height={zero} /></clipPath><clipPath id="{uid}b"><rect y={zero} width={L} height={H - zero} /></clipPath>
  {#each S as s, i (s.n)}{#if i}<line x1={s.x} x2={s.x} y1="0" y2={H} />{/if}<text class={{ ici: s.n === vu.n }} x={(s.x + s.fin) / 2} y="13">{s.score.join('-')}</text>{/each}
  {#if vise !== null}<rect class="sous" x={X(elan.debuts[vise])} width={Math.max(2, X(fins[vise]) - X(elan.debuts[vise]))} y={M} height={H - M} />{/if}
  <g class="venir"><g clip-path="url(#{uid}h)"><path class="a nous" d={aire} /><path class="t nous" d={trace} /></g><g clip-path="url(#{uid}b)"><path class="a eux" d={aire} /><path class="t eux" d={trace} /></g></g><line class="z" x1="0" x2={L} y1={zero} y2={zero} />
  {#each J as j, i (i)}{#if j.break}<circle class={j.qui ? 'eux' : 'nous'} cx={X(fins[i])} cy={Y(elan.c[fins[i]])} r="4.5" />{/if}{/each}
</svg>{/if}</div>
<p class="leg"><span class="nous">{noms[0]} mène aux points</span><span class="eux">{noms[1]}</span><span class="br">Break</span></p>
{#if sets.length > 1}<div class="choix" role="group" aria-label="Le set">{#each sets as s (s.n)}<button type="button" class="p" aria-pressed={s.n === vu.n} onclick={() => { choisi = s.n; vise = null; }}>Set {s.n}<b class="tab">{s.score.join('-')}</b></button>{/each}</div>{/if}
<ol>{#each vu.jeux as j, i (i)}<li class={{ vise: J[vise] === j }} aria-label={dire(j)}><b class="tab"><span class={{ g: j.qui === 0 }}>{j.apres[0]}</span><span class={{ g: j.qui === 1 }}>{j.apres[1]}</span></b><i class={['sert', { bas: j.sert === 1, sans: j.sert === null }]}></i><span class="pts">{#each j.points as p, k (k)}<i class={p === 0 ? 'nous' : p === 1 ? 'eux' : 'trou'}></i>{/each}</span>{#if j.decisif}<em>Jeu décisif</em>{:else if j.break}<em class={j.qui ? 'eux' : 'nous'}>Break</em>{/if}</li>{#if j.manque}<li class="manque">{j.manque > 1 ? `${j.manque} jeux non relevés` : 'Un jeu non relevé'}</li>{/if}{/each}</ol>
{#if recit.releves < recit.tous}<p class="note">{recit.releves} jeux relevés sur {recit.tous}.</p>{/if}

<style>
  svg { display: block; touch-action: pan-y; } line { stroke: var(--zero); stroke-dasharray: 2 4; } .z { stroke-dasharray: none; } text { fill: var(--e3); font-size: 15px; text-anchor: middle; } .ici { fill: var(--encre); font-weight: 600; } .sous { fill: var(--voile2); } path { fill: none; } .a.nous { fill: var(--c); opacity: 0.22; } .a.eux { fill: var(--e3); opacity: 0.22; } .t { stroke-width: 2.4; stroke-linejoin: round; } .t.nous { stroke: var(--c); } .t.eux { stroke: var(--e3); } circle { stroke: var(--carte); stroke-width: 2.5; } circle.nous { fill: var(--c); } circle.eux { fill: var(--e2); } .venir { animation: derouler 0.9s var(--souple) both; } @keyframes derouler { from { clip-path: inset(0 100% 0 0); } to { clip-path: inset(0); } }
  .leg { display: flex; flex-wrap: wrap; gap: 4px 16px; padding: 8px 0 14px; color: var(--e2); font-size: 15px; } .leg span::before { content: ''; display: inline-block; width: 10px; height: 10px; border-radius: 5px; margin-right: 7px; background: var(--e3); } .leg .nous::before { background: var(--c); } .leg .br::before { background: none; box-shadow: inset 0 0 0 2.5px var(--e2); }
  .choix { display: flex; gap: 6px; padding-bottom: 8px; overflow-x: auto; scrollbar-width: none; } .choix .p { background: var(--voile1); } .choix .p[aria-pressed='true'] { background: var(--encre); color: var(--fond); } .choix b { font-weight: 600; }
  ol { list-style: none; margin: 0; padding: 0; } li { display: grid; grid-template-columns: 38px 10px minmax(0, 1fr) auto; align-items: center; gap: 10px; min-height: 38px; border-radius: 9px; padding: 0 8px; margin: 0 -8px; transition: background 0.2s; } li + li { box-shadow: 0 -1px var(--voile1); } .vise { background: var(--choix); } li > b { display: flex; justify-content: space-between; font-weight: 400; color: var(--e3); } .g { color: var(--encre); font-weight: 700; }
  .sert { width: 9px; height: 9px; border-radius: 50%; background: var(--balle); transform: translateY(-6px); } .bas { transform: translateY(6px); } .sans { visibility: hidden; } .pts { display: flex; gap: 3px; } .pts i { flex: 0 1 11px; min-width: 4px; height: 11px; border-radius: 99px; } .pts .nous { background: var(--c); transform: translateY(-6px); } .pts .eux { background: var(--e3); transform: translateY(6px); } .pts .trou { background: none; box-shadow: inset 0 0 0 1.5px var(--zero); }
  em { font-style: normal; font-size: 13px; font-weight: 600; padding: 2px 9px; border-radius: 99px; color: var(--e2); box-shadow: inset 0 0 0 1.5px var(--zero); white-space: nowrap; } em.nous { background: var(--c); color: var(--fond); box-shadow: none; } .manque { display: block; color: var(--e3); padding: 8px; } .note { color: var(--e3); padding-top: 10px; }
</style>
