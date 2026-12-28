<script>
  // L'avantage, DESSINE : la chance que donne la cote (un noeud), celle que
  // donne le modele (la demi-balle), et l'ecart entre les deux.
  import Lien from './Lien.svelte';
  import { cote, nombre, quand } from '../lib/format.js';
  let { matchs, maintenant } = $props();
  const jauges = $derived(matchs.map((m) => ({ m, marche: 100 / m.prix, modele: 100 / m.juste })));
</script>

<ul>
  <li class="legende" aria-hidden="true"><span></span><span class="cles"><i class="noeud"></i>chance selon la cote <i class="demi"></i>selon le modèle</span><span></span></li>
  {#each jauges as { m, marche, modele }, i (m.id)}
    <li>
      <span class="qui"><b><Lien vers={m.lien}>{m.joueur}</Lien></b><span>{m.adverse}, {quand(m.quand, maintenant)}</span></span>
      <span class="jauge" role="img" aria-label="La cote de {cote(m.prix)} donne {nombre(marche)} % de chances, le modèle {nombre(modele)} %">
        <span class="ecart" style:left="{marche}%" style:width="{modele - marche}%" style:--n={i}></span>
        <span class="noeud" style:left="{marche}%"></span>
        <span class="demi" style:left="{modele}%"></span>
        <span class="val a" style:right="{100 - marche}%">{nombre(marche)}</span><span class="val b" style:left="{modele}%">{nombre(modele)}{'\u00a0'}%</span>
      </span>
      <span class="chiffre gain">+{nombre(m.avantage, 1)}{'\u00a0'}%</span>
    </li>
  {/each}
</ul>

<style>
  ul { display: grid; }
  li { display: grid; grid-template-columns: minmax(0, 15rem) minmax(0, 1fr) 6.4rem; align-items: center; gap: 26px; padding: 12px 0; border-top: 1px solid var(--trait); }
  .legende { border: 0; padding: 0 0 10px; color: var(--encre2); font-size: 0.95rem; }
  .cles i { position: static; display: inline-block; vertical-align: -3px; margin: 0 8px 0 0; } .cles .demi { margin-left: 18px; }
  .qui b, .qui span { display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } .qui b { font-weight: 700; } .qui span { color: var(--encre2); font-size: 0.95rem; }
  .jauge { position: relative; height: 22px; background: linear-gradient(var(--trait), var(--trait)) center / 100% 3px no-repeat; }
  .ecart { position: absolute; top: 6px; height: 10px; background: linear-gradient(90deg, var(--logo-bas), var(--logo-haut)); transform-origin: left; animation: pousser 0.7s cubic-bezier(0.3, 1, 0.4, 1) backwards; animation-delay: calc(var(--n) * 60ms + 200ms); }
  @keyframes pousser { from { transform: scaleX(0); } }
  .noeud { position: absolute; top: 3px; width: 16px; height: 16px; margin-left: -8px; border-radius: 50%; border: 3px solid var(--encre); background: var(--fond); }
  .demi { position: absolute; top: 0; width: 12px; height: 22px; border-radius: 3px 99px 99px 3px; background: linear-gradient(var(--logo-haut), var(--logo-bas)); }
  .val { position: absolute; top: 0; line-height: 22px; font-variant-numeric: tabular-nums; color: var(--encre2); font-weight: 600; background: var(--fond); padding: 0 6px; } .val.a { margin-right: 11px; } .val.b { margin-left: 15px; color: var(--encre); }
  li > .chiffre { font-size: 1.7rem; text-align: right; }
  @media (max-width: 720px) { li { grid-template-columns: minmax(0, 1fr) auto; gap: 6px 14px; } .jauge { grid-column: 1 / -1; order: 3; } .legende .cles { grid-column: 1 / -1; } .legende > span:empty { display: none; } }
</style>
