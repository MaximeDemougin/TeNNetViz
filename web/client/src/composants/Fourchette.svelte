<script>
  // Le point : ce qu'on a eu. La barre : ce que le hasard permet, neuf fois sur
  // dix. Le trait : l'attendu. Grise, elle ne prouve rien.
  import { borner, pourcent } from '../lib/format.js';
  let { roi, bas, haut, attendu, verdict, max = 45 } = $props();
  const x = (v) => 50 + borner(v / max, -1, 1) * 50;
</script>

{#if bas === null}<span class="peu">trop peu</span>
{:else}<span class="j {verdict}" role="img" aria-label="Entre {pourcent(bas)} et {pourcent(haut)}, neuf fois sur dix" title="Entre {pourcent(bas)} et {pourcent(haut)}, neuf fois sur dix. Attendu : {pourcent(attendu)}">
    <i class="z"></i><i class="f" style:left="{x(bas)}%" style:width="{x(haut) - x(bas)}%"></i><i class="a" style:left="{x(attendu)}%"></i><i class="p" style:left="{x(roi)}%"></i></span>{/if}

<style>
  .j { display: inline-block; position: relative; width: 120px; height: 16px; vertical-align: middle; } i { position: absolute; }
  .z { left: 50%; top: 0; bottom: 0; width: 1px; background: var(--trait2); } .f { top: 7px; height: 2px; border-radius: 2px; background: var(--e3); } .p { top: 4px; width: 8px; height: 8px; margin-left: -4px; border-radius: 50%; background: var(--e2); } .a { top: 2px; bottom: 2px; width: 2px; margin-left: -1px; background: var(--bleu); }
  .gagnant .f, .gagnant .p { background: var(--vert); } .perdant .f, .perdant .p { background: var(--rouge); } .peu { color: var(--e3); font-size: 15px; }
</style>
