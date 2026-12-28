<script>
  let { allume, changer, children } = $props();
</script>

<button type="button" role="switch" aria-checked={allume} onclick={() => changer(!allume)}>{@render children()}<i></i></button>

<style>
  button { display: flex; align-items: center; justify-content: space-between; gap: 14px; width: 100%; min-height: 44px; } i { width: 42px; height: 26px; border-radius: 99px; background: var(--leve3); position: relative; flex: none; transition: background 0.3s; } i::after { content: ''; position: absolute; top: 3px; left: 3px; width: 20px; height: 20px; border-radius: 50%; background: var(--encre); transition: translate 0.35s var(--souple); } [aria-checked='true'] i { background: var(--marque); } [aria-checked='true'] i::after { translate: 16px; }
</style>
