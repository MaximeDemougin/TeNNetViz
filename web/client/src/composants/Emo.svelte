<script>
  // L'emoji d'un mot. Il passe par le style : le texte de la page reste du texte.
  import { EMOJIS } from '../lib/emojis.js';
  let { de, apres = false } = $props();
</script>

{#if EMOJIS[de]}<span class={['emo', { apres }]} data-e={EMOJIS[de]} aria-hidden="true"></span>{/if}
