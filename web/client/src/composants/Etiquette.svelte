<script>
  // Le circuit, en toutes lettres et dans sa couleur.
  let { circuit } = $props();
</script>

<span data-circuit={circuit}>{circuit}</span>

<style>
  span { display: inline-block; background: var(--plein); color: var(--sur); font-weight: 700; font-size: 0.85rem; line-height: 1; padding: 5px 10px; border-radius: 99px; white-space: nowrap; }
</style>
