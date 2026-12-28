<script>
  // Deux poignees sur une regle : un minimum et un maximum.
  let { nom, bornes, valeur, pas, ecrire, changer } = $props();
  const v = $derived(valeur ?? bornes), part = (x) => ((x - bornes[0]) / (bornes[1] - bornes[0] || 1)) * 100;
  function bouger(e, i) {
    const x = +e.currentTarget.value, n = i ? [v[0], Math.max(x, v[0])] : [Math.min(x, v[1]), v[1]];
    e.currentTarget.value = n[i];
    changer(n[0] <= bornes[0] && n[1] >= bornes[1] ? null : n);
  }
</script>

<h3>{nom}<span>{ecrire(v[0])} à {ecrire(v[1])}</span></h3>
<div><i style:left="{part(v[0])}%" style:right="{100 - part(v[1])}%"></i>
  {#each [0, 1] as i (i)}<input type="range" aria-label="{nom}, {i ? 'maximum' : 'minimum'}" min={bornes[0]} max={bornes[1]} step={pas} value={v[i]} oninput={(e) => bouger(e, i)} />{/each}</div>

<style>
  h3 { font-size: 15px; font-weight: 400; color: var(--e2); margin: 12px 0 2px; display: flex; justify-content: space-between; } h3 span { color: var(--vert); }
  div { position: relative; height: 28px; } div::before, i { content: ''; position: absolute; top: 12px; height: 4px; border-radius: 9px; background: #2c313b; left: 0; right: 0; } i { background: var(--vert); }
  input { position: absolute; inset: 0; width: 100%; height: 28px; margin: 0; appearance: none; background: none; pointer-events: none; }
  input::-webkit-slider-thumb { appearance: none; pointer-events: auto; width: 17px; height: 17px; border-radius: 50%; background: var(--vert); border: 2px solid var(--menu); cursor: grab; } input::-moz-range-thumb { pointer-events: auto; width: 14px; height: 14px; border-radius: 50%; background: var(--vert); border: 2px solid var(--menu); }
  @media (max-width: 900px) { div { height: 40px; } div::before, i { top: 18px; } input { height: 40px; } input::-webkit-slider-thumb { width: 24px; height: 24px; } }
</style>
