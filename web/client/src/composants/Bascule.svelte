<script>
  let { allume, changer, children } = $props();
</script>

<button type="button" role="switch" aria-checked={allume} onclick={() => changer(!allume)}>
  <span class="piste"><i></i></span>{@render children()}
</button>

<style>
  button { display: inline-flex; align-items: center; gap: 10px; border: 0; background: none; padding: 0; min-height: 44px; font-weight: 500; color: var(--encre2); white-space: nowrap; }
  button:hover, button[aria-checked='true'] { color: var(--encre); }
  .piste { width: 38px; height: 22px; border-radius: 11px; background: var(--trait); padding: 3px; transition: background 0.2s; }
  i { display: block; width: 16px; height: 16px; border-radius: 50%; background: var(--encre2); transition: transform 0.2s, background 0.2s; }
  [aria-checked='true'] .piste { background: var(--encre); } [aria-checked='true'] i { transform: translateX(16px); background: var(--fond); }
</style>
