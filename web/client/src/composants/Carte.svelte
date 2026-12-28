<script>
  // Un grand chiffre, et une phrase dessous.
  import Emo from './Emo.svelte';
  import Nombre from './Nombre.svelte';
  import { lueur } from '../lib/bulle.svelte.js';
  let { teinte, titre, valeur, children } = $props();
</script>

<div class="k" style:--t="var(--{teinte})" {@attach lueur}>
  <h3><Emo de={titre} />{titre}</h3>
  <p class="n"><Nombre valeur={valeur.replaceAll('\u202f', '\u00a0')} /></p>
  <p class="s">{@render children()}</p>
</div>

<style>
  .k { position: relative; isolation: isolate; overflow: hidden; background: linear-gradient(105deg, var(--carte) 38%, color-mix(in srgb, var(--t) 15%, var(--carte))); border-radius: 20px; padding: 22px var(--bord) 22px; transition: translate 0.45s var(--souple), box-shadow 0.35s; box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--t) 18%, transparent); } .k::before { content: ''; position: absolute; inset: 0; z-index: -1; background: radial-gradient(260px circle at var(--mx, 50%) var(--my, 0), color-mix(in srgb, var(--t) 17%, transparent), transparent 70%); opacity: 0; transition: opacity 0.35s; }
  h3 { font-size: 16px; font-weight: 400; color: var(--e2); white-space: nowrap; }  .n { font-size: clamp(30px, 2.7vw, 42px); font-weight: 700; line-height: 1.15; color: var(--t); letter-spacing: -0.03em; white-space: nowrap; margin-top: 6px; } .s { color: var(--e2); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  @media (hover: hover) { .k:hover { translate: 0 -3px; box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--t) 45%, transparent), var(--ombre1); } .k:hover::before { opacity: 1; } }
  @media (max-width: 600px) { .k { padding: 15px 16px 16px; border-radius: 20px; } h3 { font-size: 15px; }  .n { font-size: 30px; } .s { font-size: 15px; white-space: normal; } }
</style>
