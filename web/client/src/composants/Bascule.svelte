<script>
  let { allume, changer, children } = $props();
</script>

<button type="button" role="switch" aria-checked={allume} onclick={() => changer(!allume)}>
  <span class="piste"><i></i></span>{@render children()}
</button>

<style>
  button { display: inline-flex; align-items: center; gap: 9px; border: 0; background: none; padding: 0; min-height: 44px; color: var(--encre2); white-space: nowrap; }
  button:hover, button[aria-checked='true'] { color: var(--encre); }
  .piste { width: 32px; height: 18px; border-radius: 9px; border: 1px solid var(--neutre); padding: 3px; }
  i { display: block; width: 10px; height: 10px; border-radius: 50%; background: var(--encre2); transition: transform 0.2s, background 0.2s; }
  [aria-checked='true'] .piste { border-color: var(--encre); } [aria-checked='true'] i { transform: translateX(14px); background: var(--encre); }
</style>
