<script>
  // La liste continue d'elle-meme quand on en approche du bout.
  let { reste, plus, auto = true, texte = 'Voir la suite' } = $props();
  let bout = $state();
  $effect(() => { if (!bout || !auto) return; const o = new IntersectionObserver((e) => e[0].isIntersecting && plus(), { rootMargin: '500px' }); o.observe(bout); return () => o.disconnect(); });
</script>

{#if reste > 0}<p bind:this={bout}><button type="button" class="bt" onclick={plus}>{texte}</button></p>{/if}

<style> p { text-align: center; padding: 18px 0; } </style>
