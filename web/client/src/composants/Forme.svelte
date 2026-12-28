<script>
  // Les derniers paris, du plus ancien au plus recent. La forme le dit autant que
  // la couleur : haut, gagne ; bas, perdu.
  let { paris, n = 10 } = $props();
  const L = $derived(paris.slice(-n)), g = $derived(L.filter((o) => o.gain > 0).length);
</script>

<span role="img" aria-label="{g} gagnés sur les {L.length} derniers">{#each L as o, i (o.rang)}<i class={{ g: o.gain > 0 }} style:--i={i}></i>{/each}</span>

<style> span { display: inline-flex; align-items: center; gap: 4px; height: 22px; vertical-align: middle; } i { width: 6px; height: 9px; border-radius: 5px; translate: 0 5px; background: var(--rouge); transition: height 0.35s var(--souple), translate 0.35s var(--souple); } .g { height: 16px; translate: 0 -3px; background: var(--vert); } :global(tr.clic:hover) i { height: 7px; translate: 0 7px; transition-delay: calc(var(--i) * 18ms); } :global(tr.clic:hover) .g { height: 21px; translate: 0; } </style>
