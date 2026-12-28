<script>
  // Le logo, vivant : chaque pari en cours est un noeud, son circuit va a la
  // balle, et l'epaisseur du trait dit la mise.
  import { argent, cote, pluriel, quand } from '../lib/format.js';
  import Chiffre from './Chiffre.svelte';

  let { paris, unites, maintenant, max = 12 } = $props();
  const uid = $props.id();
  const LIGNE = 46;
  let boite = $state(900), largeur = $state(300), vise = $state(null);
  const etroit = $derived(boite < 640);
  const montres = $derived(paris.slice(0, max)), n = $derived(montres.length), H = $derived(Math.max(n * LIGNE, 190));
  const forte = $derived(Math.max(...paris.map((p) => p.mise), 0.01));
  const engage = $derived(paris.reduce((s, p) => s + p.mise, 0));

  // La demi-balle garde les proportions du logo : deux fois plus haute que large.
  const hb = $derived(Math.max(170, Math.min(300, H * 0.62))), lb = $derived(hb * 0.503);
  const bx = $derived(largeur - lb), by = $derived((H - hb) / 2);
  const depart = $derived((H - n * LIGNE) / 2);
  const circuits = $derived.by(() => {
    if (etroit) return montres.map((_, i) => { const y = i * LIGNE + LIGNE / 2; return `M14 ${y}H18L32 ${y + 14}V${n * LIGNE + 6}L-28 ${n * LIGNE + 66}V${n * LIGNE + 84}`; });
    const dy = montres.map((_, i) => by + hb * (n === 1 ? 0.5 : 0.13 + (0.74 * i) / (n - 1)) - (depart + i * LIGNE + LIGNE / 2));
    // Des coudes a 45 degres, comme sur un circuit imprime -- plus raides si la
    // place manque, mais tous du meme angle : ils ne se croisent jamais.
    const k = Math.min(1, (bx - 46) / Math.max(...dy.map(Math.abs), 1));
    return montres.map((_, i) => { const y = depart + i * LIGNE + LIGNE / 2; return `M13 ${y}H28L${28 + Math.abs(dy[i]) * k} ${y + dy[i]}H${bx + 2}`; });
  });
  const choisi = $derived(vise === null ? null : montres[vise]);
</script>

<div class={['reseau', { etroit }]} bind:clientWidth={boite}>
  <ul style:padding-top="{etroit ? 0 : depart}px">
    {#each montres as p, i (p.id)}
      <li class={[{ commence: p.commence, vise: vise === i }]} style:height="{LIGNE}px">
        <svelte:element this={p.lien ? 'a' : 'button'} class="ligne" type={p.lien ? undefined : 'button'} href={p.lien} target={p.lien ? '_blank' : undefined} rel={p.lien ? 'noopener noreferrer' : undefined} role={p.lien ? undefined : 'group'} onpointerenter={() => (vise = i)} onpointerleave={() => (vise = null)} onfocus={() => (vise = i)} onblur={() => (vise = null)}
          aria-label="{p.joueur} contre {p.adverse}, {p.commence ? 'commencé' : quand(p.quand, maintenant)}, cote {cote(p.cote)}, mise {argent(p.mise, unites)}, gain possible {argent(p.possible, unites, true)}">
          <span class="heure">{p.commence ? 'commencé' : quand(p.quand, maintenant)}</span>
          <span class="qui"><b>{p.joueur}</b> <span>{p.adverse}</span></span>
          <span class="chiffre cote">{cote(p.cote)}</span>
          <span class="mise">{argent(p.mise, unites)}</span>
        </svelte:element>
      </li>
    {/each}
  </ul>
  <div class="schema" bind:clientWidth={largeur} style:height={etroit ? 'auto' : `${H}px`}>
    <svg width={etroit ? 48 : largeur} height={etroit ? n * LIGNE + 82 : H} aria-hidden="true">
      <defs><linearGradient id="{uid}v" x1="0" y1="0" x2="0" y2="1"><stop stop-color="var(--logo-haut)" /><stop offset="1" stop-color="var(--logo-bas)" /></linearGradient></defs>
      {#each circuits as d, i (montres[i].id)}
        <path class={['circuit', { chaud: montres[i].commence, vise: vise === i, eteint: vise !== null && vise !== i }]} {d} pathLength="1" style:stroke-width={1.6 + (3.6 * montres[i].mise) / forte} style:--n={i} />
        {#if montres[i].commence}<circle class="point" r="4.500" style:offset-path="path('{d}')" />{/if}
      {/each}
      {#each montres as p, i (p.id)}
        <circle class={['noeud', { chaud: p.commence, vise: vise === i }]} cx="7" cy={(etroit ? 0 : depart) + i * LIGNE + LIGNE / 2} r="5.500" />
      {/each}
    </svg>
    <div class="balle" style:left={etroit ? null : `${bx}px`} style:top={etroit ? null : `${by}px`} style:width="{etroit ? 230 : lb}px" style:height="{etroit ? 116 : hb}px">
      <svg viewBox="80 4 75 149" preserveAspectRatio="none" aria-hidden="true"><path fill="url(#{uid}v)" d="M80 16Q80 4 91 4C128 7 155 39 155 78.500S128 150 91 153Q80 153 80 141Z" /></svg>
      <p aria-live="polite">
        <span class="chiffre"><Chiffre valeur={choisi ? argent(choisi.possible, unites, true) : argent(engage, unites)} /></span>
        <span>{choisi ? 'si ça passe' : pluriel(paris.length, 'pari')}</span>
      </p>
    </div>
  </div>
</div>
{#if paris.length > max}<p class="reste">et {pluriel(paris.length - max, 'autre')}, plus tard</p>{/if}

<style>
  .reseau { display: grid; grid-template-columns: minmax(0, 1.55fr) minmax(230px, 1fr); }
  .ligne { display: grid; grid-template-columns: 6.8rem minmax(0, 1fr) 3.6rem 3.8rem; align-items: center; column-gap: 14px; width: 100%; height: 100%; padding: 0 12px 0 0; border: 0; background: none; text-align: left; text-decoration: none; cursor: default; border-bottom: 1px solid var(--trait); transition: background 0.15s; }
  a.ligne { cursor: pointer; }
  li:last-child .ligne { border-bottom-color: transparent; }
  li.vise .ligne { background: linear-gradient(90deg, transparent, var(--creux)); }
  .heure { color: var(--encre2); font-variant-numeric: tabular-nums; white-space: nowrap; }
  .commence .heure { color: var(--vert); font-weight: 700; }
  .qui { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .qui b { font-weight: 700; } .qui span { color: var(--encre2); margin-left: 4px; }
  .cote { font-size: 1.55rem; text-align: right; }
  .mise { color: var(--encre2); text-align: right; font-variant-numeric: tabular-nums; }
  .schema { position: relative; }
  .schema > svg { display: block; overflow: visible; }
  .circuit { fill: none; stroke: var(--neutre); stroke-linejoin: round; stroke-dasharray: 1; animation: tirer 0.9s cubic-bezier(0.5, 0, 0.1, 1) backwards; animation-delay: calc(var(--n) * 45ms + 250ms); transition: stroke 0.2s, opacity 0.2s; }
  @keyframes tirer { from { stroke-dashoffset: 1; } to { stroke-dashoffset: 0; } }
  .circuit.chaud, .circuit.vise { stroke: var(--vert); }
  .circuit.eteint { opacity: 0.35; }
  .noeud { fill: var(--fond); stroke: var(--encre); stroke-width: 2.6; transition: r 0.2s; }
  .noeud.chaud { fill: var(--vert); stroke: var(--vert); } .noeud.vise { r: 7.5px; stroke: var(--vert); }
  .point { fill: var(--encre); animation: courir 2.4s cubic-bezier(0.5, 0, 0.5, 1) 1.4s infinite; opacity: 0; }
  @keyframes courir { 0% { offset-distance: 0%; opacity: 0; } 8%, 88% { opacity: 1; } 100% { offset-distance: 100%; opacity: 0; } }
  .balle { position: absolute; animation: arriver 0.7s cubic-bezier(0.2, 1.2, 0.3, 1) backwards; transform-origin: left center; }
  @keyframes arriver { from { transform: scale(0.6); opacity: 0; } }
  .balle > svg { position: absolute; inset: 0; width: 100%; height: 100%; }
  .balle p { position: absolute; inset: 0 14% 0 0; display: grid; place-content: center; justify-items: center; color: var(--sur-logo); font-weight: 600; line-height: 1.15; text-align: center; }
  .balle .chiffre { font-size: 2.7rem; }
  .reste { color: var(--encre2); margin-top: 8px; }
  .etroit { grid-template-columns: minmax(0, 1fr) 40px; }
  .etroit .ligne { grid-template-columns: minmax(0, 1fr) 3.2rem 3rem; column-gap: 8px; grid-template-areas: 'q c m' 'h c m'; align-content: center; padding-right: 6px; }
  .etroit .qui { grid-area: q; } .etroit .qui span { display: none; } .etroit .heure { grid-area: h; font-size: 0.92rem; line-height: 1.1; } .etroit .cote { grid-area: c; } .etroit .mise { grid-area: m; }
  /* Sur un telephone la balle tourne d'un quart : les circuits y tombent. */
  .etroit .balle { position: relative; margin-left: -190px; transform-origin: top center; }
  .etroit .balle > svg { inset: auto; left: 50%; top: 50%; width: 116px; height: 230px; transform: translate(-50%, -50%) rotate(90deg); }
  .etroit .balle p { inset: 0 0 16% 0; }
</style>
