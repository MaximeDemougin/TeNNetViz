<script>
  import { COLONNES_PARIS, exporter } from '../lib/exporter.js';
  let { paris } = $props();
  let dit = $state('');
  async function aller() { dit = await exporter('paris.csv', COLONNES_PARIS, paris); setTimeout(() => (dit = ''), 2500); }
</script>

<button type="button" class="bt" disabled={!paris.length} onclick={aller}>{dit || 'Exporter en CSV'}</button>
