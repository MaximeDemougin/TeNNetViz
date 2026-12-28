<script>
  // Un interrupteur : un noeud qui glisse sur son circuit.
  let { allume, changer, children } = $props();
</script>

<button type="button" role="switch" aria-checked={allume} onclick={() => changer(!allume)}>
  <span class="piste"><i></i></span>{@render children()}
</button>

<style>
  button { display: inline-flex; align-items: center; gap: 10px; border: 0; background: none; padding: 0; min-height: 44px; font-weight: 500; color: var(--encre2); white-space: nowrap; }
  button:hover, button[aria-checked='true'] { color: var(--encre); }
  .piste { position: relative; width: 44px; height: 18px; }
  .piste::before { content: ''; position: absolute; left: 0; right: 0; top: 7.5px; height: 3px; background: var(--trait); border-radius: 3px; transition: background 0.2s; }
  i { position: absolute; left: 0; top: 0; width: 18px; height: 18px; border-radius: 50%; border: 3px solid var(--encre2); background: var(--fond); transition: transform 0.28s cubic-bezier(0.3, 1.4, 0.4, 1), background 0.2s, border-color 0.2s; }
  [aria-checked='true'] .piste::before { background: var(--vert); }
  [aria-checked='true'] i { transform: translateX(26px); background: var(--vert); border-color: var(--vert); }
</style>
