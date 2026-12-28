<script>
  // La feuille du detail : elle glisse par-dessus, on la repousse pour revenir.
  import Icone from './Icone.svelte';
  import { calme } from '../lib/mouvement.js';
  let { fermer, nom, haut = null, serre = false, children } = $props();
  let boite, part = $state(false), y = $state(0), prise = null;
  $effect(() => { boite.showModal(); boite.focus(); });
  $effect(() => { haut; boite.scrollTop = 0; });
  export function partir() { if (part) return; part = true; setTimeout(() => boite?.close(), calme ? 0 : 230); }
  // Au telephone, on la tire vers le bas par sa poignee.
  function prendre(e) { prise = e.clientY; e.currentTarget.setPointerCapture(e.pointerId); }
  function tirer(e) { if (prise !== null) y = Math.max(0, e.clientY - prise); }
  function lacher() { if (prise === null) return; prise = null; if (y > 110) partir(); else y = 0; }
</script>

<dialog bind:this={boite} tabindex="-1" class={{ part, tenue: y > 0 }} style:--y="{y}px" aria-label={nom} oncancel={(e) => { e.preventDefault(); partir(); }} onclose={fermer} onclick={(e) => e.target === boite && partir()}>
  <div class="poignee" role="presentation" onpointerdown={prendre} onpointermove={tirer} onpointerup={lacher} onpointercancel={lacher}><i></i></div>
  <div class={['dedans', { serre }]}><button type="button" class="x" aria-label="Fermer" onclick={partir}><Icone nom="fermer" taille={15} /></button>{@render children()}</div>
</dialog>

<style>
  dialog { position: fixed; inset: 14px 14px 14px auto; width: min(500px, calc(100vw - 28px)); height: auto; max-height: none; max-width: none; margin: 0; padding: 0; border: 0; border-radius: 20px; background: var(--carte); color: inherit; overflow-y: auto; overscroll-behavior: contain; outline: 0; animation: glisser 0.55s var(--souple); box-shadow: var(--ombre2); scrollbar-width: thin; }
  dialog::backdrop { background: color-mix(in srgb, var(--fond) 66%, transparent); backdrop-filter: blur(3px); animation: voiler 0.35s ease; } @keyframes glisser { from { transform: translateX(70px); opacity: 0; } } @keyframes voiler { from { opacity: 0; } }
  .part { transform: translateX(70px); opacity: 0; transition: transform 0.23s ease-in, opacity 0.23s ease-in; } .part::backdrop { opacity: 0; transition: opacity 0.23s; }
  .dedans { position: relative; padding: 34px 34px 40px; } .serre { padding: 14px 6px 10px !important; } .serre :global(.corps > :first-child) { padding-right: 62px; } .serre .x { position: sticky; top: 14px; float: right; margin: 2px 14px -46px 0; } .poignee { display: none; } .x { position: absolute; top: 22px; right: 22px; width: 40px; height: 40px; display: grid; place-items: center; border-radius: 50%; color: var(--e2); background: var(--leve2); transition: color 0.2s, background 0.2s; z-index: 1; } .x:hover { color: var(--encre); background: var(--leve3); }
  @media (max-width: 700px) {
    dialog { inset: auto 0 0; width: 100vw; max-height: 91dvh; border-radius: 20px 20px 0 0; transform: translateY(var(--y)); transition: transform 0.4s var(--souple); } .tenue { transition: none; } @keyframes glisser { from { transform: translateY(100%); } } .part { transform: translateY(100%); opacity: 1; transition: transform 0.23s ease-in; }
    .poignee { display: grid; place-items: center; height: 26px; touch-action: none; position: sticky; top: 0; z-index: 2; background: linear-gradient(var(--carte) 60%, transparent); } .poignee i { width: 42px; height: 5px; border-radius: 9px; background: var(--zero); } .dedans { padding: 12px 22px 40px; } .x { top: 6px; right: 18px; width: 44px; height: 44px; }
  }
</style>
