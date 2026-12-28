<script>
  let { allume = $bindable(), changer = null, children } = $props();
  const clic = () => (changer ? changer(!allume) : (allume = !allume));
</script>

<button type="button" role="switch" aria-checked={allume} onclick={clic}><i></i>{@render children()}</button>

<style>
  button { display: inline-flex; align-items: center; gap: 9px; min-height: 34px; }
  i { width: 34px; height: 20px; border-radius: 99px; background: #3a3f4a; position: relative; flex: none; transition: background 0.15s; }
  i::after { content: ''; position: absolute; top: 3px; left: 3px; width: 14px; height: 14px; border-radius: 50%; background: #fff; transition: translate 0.15s; }
  [aria-checked='true'] i { background: var(--vert); } [aria-checked='true'] i::after { translate: 14px; }
  @media (max-width: 900px) { button { min-height: 44px; } }
</style>
