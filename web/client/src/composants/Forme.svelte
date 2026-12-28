<script>
  // Les derniers paris, du plus ancien au plus recent : plein, gagne ; creux, perdu.
  let { paris, n = 10 } = $props();
  const L = $derived(paris.slice(-n)), g = $derived(L.filter((o) => o.gain > 0).length);
</script>

<span role="img" aria-label="{g} gagnés sur les {L.length} derniers">{#each L as o, i (o.rang)}<i class={{ g: o.gain > 0 }} style:--i={i}></i>{/each}</span>

<style> span { display: inline-flex; align-items: center; gap: 4px; vertical-align: middle; } i { width: 8px; height: 8px; border-radius: 50%; background: rgb(243 105 104 / 0.55); transition: height 0.35s var(--souple), background 0.2s; } .g { background: var(--vert); } :global(tr.clic:hover) i { height: 7px; background: var(--rouge); transition-delay: calc(var(--i) * 18ms); } :global(tr.clic:hover) .g { height: 20px; border-radius: 5px; background: var(--vert); } </style>
