<script>
  import Emo from './Emo.svelte';
  // L'en-tete d'un groupe : le tournoi, son circuit, sa surface. Une ligne.
  let { nom, circuit, surface = '', suite = '', children } = $props();
</script>

<div class={['ou', circuit]}><Emo de={circuit} /><p><b>{nom}</b><small>{[circuit, surface.toLowerCase(), suite].filter(Boolean).join(', ')}</small></p>{@render children?.()}</div>

<style>
  div { display: flex; align-items: center; gap: 12px; padding: 18px 12px 8px; text-align: left; } p { flex: 1; display: flex; align-items: baseline; gap: 10px; white-space: nowrap; overflow: hidden; } b { font-size: 17px; } small { overflow: hidden; text-overflow: ellipsis; }
</style>
