<script>
  import Chemin from './Chemin.svelte';
  import Icone from './Icone.svelte';
  let { titre, chemin = true } = $props();
</script>

<div><a href="#plus" class="doux"><Icone nom="gauche" taille={15} />Plus</a><h1>{titre}</h1>{#if chemin}<Chemin />{/if}</div>

<style> a { display: inline-flex; align-items: center; gap: 6px; min-height: 40px; text-decoration: none; margin-left: -4px; } h1 { margin-bottom: 4px; } </style>
