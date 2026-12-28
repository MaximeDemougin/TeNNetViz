<script>
  // Le logo, redessine : cinq noeuds, cinq circuits, une demi-balle.
  let { taille = 40 } = $props();
  const uid = $props.id();
</script>

<svg viewBox="0 0 160 157" width={taille} height={taille} aria-hidden="true">
  <defs><linearGradient id="{uid}v" x1="0" y1="0" x2="0" y2="1"><stop stop-color="var(--logo-haut)" /><stop offset="1" stop-color="var(--logo-bas)" /></linearGradient></defs>
  <g fill="none" stroke="var(--logo-bas)" stroke-width="4"><path d="M58 41 67 58H76M37 57l15 9.500H76M17 77H76M37 97.500 52 87H76M58 111l9-16H76" /></g>
  <g fill="none" stroke="var(--encre)" stroke-width="3"><circle cx="55" cy="36" r="5.500" /><circle cx="31.500" cy="53.500" r="5.500" /><circle cx="10.500" cy="77" r="5.500" /><circle cx="32" cy="101" r="5.500" /><circle cx="55" cy="116" r="5.500" /></g>
  <path fill="url(#{uid}v)" fill-rule="evenodd" d="M80 16Q80 4 91 4C128 7 155 39 155 78.500S128 150 91 153Q80 153 80 141ZM131 23Q90 79 131 137 101 79 131 23Z" />
</svg>
