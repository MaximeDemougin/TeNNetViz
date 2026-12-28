<script>
  let { children, type = 'button', discret = false, occupe = false, ...reste } = $props();
</script>

<button class={[{ discret }]} {type} disabled={occupe} aria-busy={occupe} {...reste}>{@render children()}</button>

<style>
  button { border: 0; min-height: 46px; padding: 0 30px 0 22px; border-radius: var(--demi); font-weight: 700; color: var(--sur-logo);
    background: linear-gradient(var(--logo-haut), var(--logo-bas)); transition: padding 0.25s cubic-bezier(0.3, 1.4, 0.4, 1), filter 0.2s; }
  button:hover:not(:disabled) { padding-right: 42px; }
  button:active:not(:disabled) { filter: brightness(0.92); }
  button:disabled { cursor: progress; }
  .discret { background: none; box-shadow: inset 0 0 0 2px var(--trait); color: var(--encre); }
</style>
