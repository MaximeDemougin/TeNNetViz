<script>
  // L'affiche d'un match, posee sur son terrain : la surface se voit avant de se lire.
  let { surface = '', children } = $props();
  const s = $derived({ Dur: 'dur', 'Terre battue': 'terre', Gazon: 'gazon' }[surface] ?? 'salle');
</script>

<div class="terrain {s}"><svg viewBox="0 0 420 200" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><path d="M-10 14H430M-10 186H430M-10 38H430M-10 162H430M84 38V162M336 38V162M84 100H336" /><path class="filet" d="M210 2V198" /></svg><div>{@render children()}</div></div>

<style>
  .terrain { position: relative; overflow: hidden; border-radius: 14px; background: var(--s); } .dur { --s: var(--s-dur); } .terre { --s: var(--s-terre); } .gazon { --s: var(--s-gazon); } .salle { --s: var(--leve2); }
  svg { position: absolute; inset: 0; width: 100%; height: 100%; } path { fill: none; stroke: var(--encre); stroke-width: 2; opacity: 0.13; } .filet { stroke-dasharray: 3 4; stroke-width: 3; } .terrain :global(.sets2 b:not(.w, .pt)), .terrain :global(.deuxl > span:not(.moi, .gagne)), .terrain :global(.perdu) { color: var(--encre); opacity: 0.74; } .terrain > div { position: relative; padding: 18px 20px 20px; display: grid; gap: 14px; }
</style>
