<script>
  // Un nom qui ouvre la page du match -- ou un nom tout court, s'il n'y en a pas.
  let { vers, children } = $props();
</script>

{#if vers}<a href={vers} target="_blank" rel="noopener noreferrer">{@render children()}</a>{:else}{@render children()}{/if}

<style>
  a { text-decoration-thickness: 1px; text-decoration-color: transparent; text-underline-offset: 4px; }
  a:hover { text-decoration-color: currentColor; }
</style>
