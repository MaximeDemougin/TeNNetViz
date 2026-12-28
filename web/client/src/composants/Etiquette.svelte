<script>
  // Le circuit, en toutes lettres et dans sa couleur.
  let { circuit } = $props();
</script>

<span data-circuit={circuit}>{circuit}</span>

<style>
  span { display: flex; align-items: center; gap: 7px; color: var(--teinte); font-weight: 500; font-size: 0.95rem; line-height: 1; white-space: nowrap; }
  span::before { content: ''; width: 6px; height: 6px; border-radius: 50%; background: var(--plein); }
</style>
