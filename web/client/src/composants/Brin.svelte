<script>
  // La petite courbe d'une rangee : celle qui deviendra grande si on la touche.
  let { paris } = $props();
  const L = 120, H = 32, N = 44;
  const d = $derived.by(() => {
    if (!paris.length) return '';
    const a = paris[0].t, e = Math.max(paris.at(-1).t - a, 1), v = []; let c = 0, k = 0;
    for (let i = 0; i < N; i++) { while (k < paris.length && paris[k].t <= a + (e * i) / (N - 1) + 1) c += paris[k++].gain; v.push(c); }
    const hi = Math.max(0, ...v), lo = Math.min(0, ...v), h = hi - lo || 1;
    return v.map((x, i) => `${i ? 'L' : 'M'}${((i / (N - 1)) * L).toFixed(1)} ${(3 + ((hi - x) / h) * (H - 6)).toFixed(1)}`).join('');
  });
</script>

<svg viewBox="0 0 {L} {H}" preserveAspectRatio="none" aria-hidden="true"><path {d} /></svg>

<style> svg { width: 100%; height: 32px; display: block; overflow: visible; } path { fill: none; stroke: currentColor; stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; vector-effect: non-scaling-stroke; } </style>
