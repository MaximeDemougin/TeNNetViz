<script>
  // Un pari vient de se regler : ca se fete, ou ca se dit. Huit secondes, puis ca part.
  import { fly } from 'svelte/transition';
  import { backOut } from 'svelte/easing';
  import { etat, precis } from '../lib/etat.svelte.js';
  import { ton } from '../lib/format.js';
  import { calme } from '../lib/mouvement.js';
  const partir = (cle) => (etat.annonces = etat.annonces.filter((a) => a.cle !== cle)), tenir = (cle) => () => { const t = setTimeout(() => partir(cle), 8000); return () => clearTimeout(t); };
</script>

<div class="annonces" role="status">{#each etat.annonces as { cle, pari } (cle)}<button type="button" class={['an', ton(pari.gain)]} onclick={() => { etat.fiche = pari; partir(cle); }} in:fly={{ y: 60, duration: calme ? 0 : 520, easing: backOut }} out:fly={{ x: 80, duration: calme ? 0 : 220 }} {@attach tenir(cle)}>
  {#if pari.gain > 0 && !calme}<span class="pluie" aria-hidden="true">{#each { length: 12 } as _, i (i)}<i style:--i={i} style:left="{(i * 37) % 100}%"></i>{/each}</span>{/if}
  <span class="gros" data-e={pari.gain > 0 ? '🎉' : '😬'} aria-hidden="true"></span><span class="qui"><b>{pari.joueur}</b><small>{pari.gain > 0 ? 'gagné' : pari.gain < 0 ? 'perdu' : 'remboursé'} contre {pari.adverse}</small></span><b class="somme2 tab">{precis(pari.gain)}</b></button>{/each}</div>

<style>
  .annonces { position: fixed; z-index: 60; right: 26px; bottom: 26px; display: grid; gap: 10px; width: min(420px, calc(100vw - 32px)); } .an { position: relative; display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: center; gap: 14px; padding: 15px 20px; border-radius: 18px; color: var(--encre); background: linear-gradient(105deg, var(--leve2), color-mix(in srgb, var(--ici, var(--bleu)) 32%, var(--leve2))); box-shadow: 0 22px 60px rgb(0 0 0 / 0.55), inset 0 0 0 1px color-mix(in srgb, var(--ici, var(--bleu)) 55%, transparent); } .an.v { --ici: var(--vert); } .an.r { --ici: var(--rouge); }
  .gros::before { content: attr(data-e); content: attr(data-e) / ''; font-size: 32px; line-height: 1; display: block; animation: sauter 0.9s var(--souple) 0.25s; } @keyframes sauter { 30% { transform: scale(1.4) rotate(-12deg); } 60% { transform: scale(0.95) rotate(8deg); } } .qui { display: grid; white-space: nowrap; } .qui > * { overflow: hidden; text-overflow: ellipsis; } .somme2 { font-size: 22px; font-weight: 700; letter-spacing: -0.02em; color: color-mix(in srgb, var(--ici, var(--encre)) 80%, white); }
  .pluie { position: absolute; inset: -130px 0 0; overflow: hidden; pointer-events: none; } .pluie i::before { content: '💸'; font-style: normal; } .pluie i { position: absolute; top: -30px; font-size: 20px; animation: tomber 1.7s ease-in calc(var(--i) * 70ms) both; } @keyframes tomber { from { transform: none; opacity: 1; } to { transform: translateY(240px) rotate(200deg); opacity: 0; } }
  @media (max-width: 900px) { .annonces { right: 16px; bottom: calc(84px + env(safe-area-inset-bottom)); } }
</style>
