<script>
  // L'avantage, DESSINE : la chance que donne la cote (creux), celle que donne
  // le modele (plein), et l'ecart entre les deux, en vert.
  import Etiquette from './Etiquette.svelte';
  import Lien from './Lien.svelte';
  import { cote, nombre, quand } from '../lib/format.js';
  let { matchs, maintenant } = $props();
  const jauges = $derived(matchs.map((m) => ({ m, marche: 100 / m.prix, modele: 100 / m.juste })));
</script>

<ul>
  <li class="legende" aria-hidden="true"><span></span><span></span><span class="cles"><i class="point"></i>chance selon la cote <i class="point plein"></i>selon le modèle</span><span></span></li>
  {#each jauges as { m, marche, modele }, i (m.id)}
    <li data-circuit={m.circuit}>
      <span class="etiq"><Etiquette circuit={m.circuit} /></span>
      <span class="qui"><b><Lien vers={m.lien}>{m.joueur}</Lien></b><span>{m.adverse}, {quand(m.quand, maintenant)}</span></span>
      <span class="jauge" role="img" aria-label="La cote de {cote(m.prix)} donne {nombre(marche)} % de chances, le modèle {nombre(modele)} %">
        <span class="ecart" style:left="{marche}%" style:width="{modele - marche}%" style:--n={i}></span>
        <span class="point" style:left="{marche}%"></span>
        <span class="point plein" style:left="{modele}%"></span>
        <span class="val a" style:right="{100 - marche}%">{nombre(marche)}</span><span class="val b" style:left="{modele}%">{nombre(modele)}{'\u00a0'}%</span>
      </span>
      <span class="chiffre">+{nombre(m.avantage, 1)}{'\u00a0'}%</span>
    </li>
  {/each}
</ul>

<style>
  ul { display: grid; gap: 8px; }
  li { display: grid; grid-template-columns: 4.9rem minmax(0, 14rem) minmax(0, 1fr) 6rem; align-items: center; gap: 22px; padding: 12px 20px; border-radius: 20px; background: var(--plan); }
  .legende { background: none; padding-block: 0 4px; color: var(--encre2); }
  .cles i { position: static; display: inline-block; vertical-align: -3px; margin: 0 8px 0 0; } .cles .plein { margin-left: 18px; }
  .qui b, .qui > span { display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; line-height: 1.3; } .qui b { font-weight: 700; font-size: 1.08rem; } .qui > span { color: var(--encre2); }
  .jauge { position: relative; height: 24px; background: linear-gradient(var(--creux), var(--creux)) center / 100% 8px no-repeat; border-radius: 99px; }
  .ecart { position: absolute; top: 5px; height: 14px; background: var(--plein); transform-origin: left; animation: pousser 0.7s cubic-bezier(0.3, 1, 0.4, 1) backwards; animation-delay: calc(var(--n) * 60ms + 200ms); }
  @keyframes pousser { from { transform: scaleX(0); } }
  .point { position: absolute; top: 2px; width: 20px; height: 20px; margin-left: -10px; border-radius: 50%; border: 4px solid var(--teinte, var(--encre)); background: var(--plan); } .plein { background: var(--teinte, var(--encre)); }
  .legende .point { border-color: var(--encre2); } .legende .plein { background: var(--encre2); }
  .val { position: absolute; top: 0; line-height: 24px; font-variant-numeric: tabular-nums; color: var(--encre2); font-weight: 600; background: var(--plan); padding: 0 7px; } .val.a { margin-right: 11px; } .val.b { margin-left: 11px; color: var(--encre); font-weight: 700; }
  li > .chiffre { font-size: 1.42rem; text-align: right; }
  @media (max-width: 720px) { li { grid-template-columns: auto minmax(0, 1fr) auto; gap: 8px 12px; padding: 13px 16px; } .jauge { grid-column: 1 / -1; order: 3; } .legende .cles { grid-column: 1 / -1; } .legende > span:empty { display: none; } .legende .cles { font-size: 0.92rem; white-space: nowrap; } .cles .plein { margin-left: 12px; }
    .qui > span { white-space: normal; } .jauge .point { width: 14px; height: 14px; top: 5px; margin-left: -7px; border-width: 3px; } .ecart { top: 7px; height: 10px; } .val.a { margin-right: 7px; } .val.b { margin-left: 7px; } }
</style>
