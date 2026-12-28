<script>
  // Un grand chiffre. Ses barres dorment en dessous : on passe dessus, et le
  // chiffre devient celui de ce mois-la. `signe` : un gain ou une perte ; chaque
  // barre garde sa couleur, et le chiffre prend celle de la barre survolee.
  import Nombre from './Nombre.svelte';
  import { lueur } from '../lib/bulle.svelte.js';
  let { teinte, titre, valeur, barres = [], signe = false, children } = $props();
  let k = $state(null);
  const hi = $derived(Math.max(0, ...barres.map((b) => b.v))), H = $derived(hi - Math.min(0, ...barres.map((b) => b.v)) || 1), la = $derived(k !== null ? barres[k] : null);
  function viser(e) { if (e.pointerType !== 'mouse') return; const r = e.currentTarget.getBoundingClientRect(); k = Math.max(0, Math.min(barres.length - 1, Math.floor(((e.clientX - r.left) / r.width) * barres.length))); }
</script>

<div class="k" style:--t="var(--{signe && la ? (la.v < 0 ? 'rouge' : 'vert') : teinte})" style:--b="var(--{signe ? 'vert' : teinte})" {@attach lueur}>
  <h3>{titre}{#if la}<span>{la.nom}</span>{/if}</h3>
  <p class="n"><Nombre valeur={(la?.dit ?? valeur).replaceAll('\u202f', '\u00a0')} vif={la !== null} /></p>
  <p class="s">{@render children()}</p>
  {#if barres.length}<div class={['bars', { vise: la }]} aria-hidden="true" onpointermove={viser} onpointerleave={() => (k = null)}>{#each barres as b, i (i)}<u class={{ moins: b.v < 0, la: i === k }} style:--i={i} style:--y="{((hi - Math.max(b.v, 0)) / H) * 100}%" style:--h="{Math.max(4, (Math.abs(b.v) / H) * 100)}%"></u>{/each}</div>{/if}
</div>

<style>
  .k { position: relative; isolation: isolate; overflow: hidden; background: var(--carte); border-radius: 20px; padding: 22px var(--bord) 22px; transition: translate 0.45s var(--souple), box-shadow 0.35s; box-shadow: inset 0 1px rgb(255 255 255 / 0.045); } .k::before { content: ''; position: absolute; inset: 0; z-index: -1; background: radial-gradient(260px circle at var(--mx, 50%) var(--my, 0), color-mix(in srgb, var(--t) 17%, transparent), transparent 70%); opacity: 0; transition: opacity 0.35s; }
  h3 { display: flex; justify-content: space-between; gap: 10px; font-size: 16px; font-weight: 400; color: var(--e2); white-space: nowrap; } h3 span { color: var(--encre); }   .n { transition: color 0.2s; font-size: clamp(30px, 2.7vw, 42px); font-weight: 700; line-height: 1.15; color: var(--t); letter-spacing: -0.03em; white-space: nowrap; margin-top: 6px; } .s { color: var(--e2); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .bars { height: 44px; margin: 16px -4px -6px; padding: 0 0 6px; display: flex; } u { flex: 1; position: relative; text-decoration: none; } u::after { content: ''; position: absolute; inset-inline: 14%; top: var(--y); height: var(--h); max-width: 26px; margin: 0 auto; background: var(--b); border-radius: 4px; opacity: 0.32; transition: top 0.6s var(--souple), height 0.6s var(--souple), opacity 0.2s, inset-inline 0.25s var(--souple); animation: pousser 0.7s var(--souple) calc(var(--i) * 25ms) backwards; } @keyframes pousser { from { transform: scaleY(0); } } .moins::after { background: var(--rouge); }
  .la::after { opacity: 1 !important; inset-inline: 4%; } .vise u:not(.la)::after { opacity: 0.2; }
  @media (hover: hover) { .k:hover { translate: 0 -3px; box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--t) 45%, transparent), 0 14px 34px rgb(0 0 0 / 0.3); } .k:hover::before { opacity: 1; } .k:hover u::after { opacity: 0.6; } }
  @media (max-width: 600px) { .k { padding: 15px 16px 16px; border-radius: 18px; } h3 { font-size: 15px; }   .n { transition: color 0.2s; font-size: 28px; } .s { font-size: 15px; white-space: normal; } .bars { display: none; } }
</style>
