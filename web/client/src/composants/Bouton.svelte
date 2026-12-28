<script>
  let { children, type = 'button', discret = false, occupe = false, ...reste } = $props();
</script>

<button class={[{ discret }]} {type} disabled={occupe} aria-busy={occupe} {...reste}>{@render children()}</button>

<style>
  button { border: 0; min-height: 44px; padding: 0 24px; border-radius: 99px; font-weight: 500; color: var(--sur-bouton); background: var(--bouton); transition: filter 0.15s; }
  button:hover:not(:disabled) { filter: brightness(1.1); }
  button:active:not(:disabled) { filter: brightness(0.92); }
  button:disabled { cursor: progress; }
  .discret { background: none; box-shadow: inset 0 0 0 1px var(--trait); color: var(--encre); }
</style>
