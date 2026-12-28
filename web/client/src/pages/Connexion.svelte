<script>
  // La page EST le logo : les deux champs et le bouton sont ses noeuds, leurs
  // circuits vont a la balle. Remplir un champ allume le sien.
  import { onMount } from 'svelte';
  import Bouton from '../composants/Bouton.svelte';
  import { connecter } from '../lib/api.js';

  let { entrer } = $props();
  const uid = $props.id();
  let identifiant = $state(''), passe = $state(''), erreur = $state(''), occupe = $state(false), gagne = $state(false), visible = $state(false);
  let page = $state(), geo = $state({ w: 0, h: 0, noeuds: [], etroit: false });
  const prets = $derived([identifiant.trim() !== '', passe !== '', identifiant.trim() !== '' && passe !== '']);

  function mesurer() {
    if (!page) return;
    const r = page.getBoundingClientRect();
    geo = { w: r.width, h: r.height, etroit: r.width < 820,
      noeuds: [...page.querySelectorAll('[data-noeud]')].map((n) => { const q = n.getBoundingClientRect(); return { x: q.right - r.left + 9, y: q.top - r.top + q.height / 2 }; }) };
  }
  onMount(() => { const o = new ResizeObserver(mesurer); o.observe(page); document.fonts?.ready.then(mesurer); mesurer(); return () => o.disconnect(); });

  // La balle : haute comme l'ecran, posee contre le bord droit. Sur un
  // telephone elle tourne d'un quart et se pose en bas.
  const balle = $derived.by(() => {
    if (geo.etroit) { const l = Math.min(geo.w * 1.02, 460); return { x: (geo.w - l) / 2, y: geo.h - l * 0.42, l, h: l }; }
    const h = Math.min(geo.h * 0.86, 820); return { x: Math.max(geo.w - h * 0.6, geo.w * 0.56), y: (geo.h - h) / 2, h, l: h * 0.503 };
  });
  const circuits = $derived(geo.noeuds.map((n, i) => {
    if (geo.etroit) { const c = geo.w - 13 - i * 10, y = balle.y - 66; return `M${n.x + 8} ${n.y}H${c - 9}L${c} ${n.y + 9}V${y}L${c - 56} ${y + 56}V${balle.y + 4}`; }
    const but = balle.y + balle.h * (0.34 + 0.16 * i), d = but - n.y, libre = balle.x - n.x - 90, k = Math.min(1, libre / Math.max(Math.abs(d), 1));
    return `M${n.x + 8} ${n.y}H${n.x + 50}L${n.x + 50 + Math.abs(d) * k} ${but}H${balle.x + 3}`;
  }));

  async function envoyer(e) {
    e.preventDefault();
    if (occupe) return;
    erreur = ''; occupe = true;
    try {
      const s = await connecter(identifiant, passe);
      gagne = true;
      const calme = matchMedia('(prefers-reduced-motion: reduce)').matches;
      setTimeout(() => entrer(s), calme ? 0 : 720);
    } catch (x) {
      erreur = x.message; occupe = false;
      page.querySelector(x.statut === 401 ? '#passe' : 'button[type=submit]')?.focus();
    }
  }
</script>

<div class={['page', { gagne }]} bind:this={page}>
  <svg class="dessin" width={geo.w} height={geo.h} aria-hidden="true">
    <defs><linearGradient id="{uid}v" x1="0" y1="0" x2="0" y2="1"><stop stop-color="var(--logo-haut)" /><stop offset="1" stop-color="var(--logo-bas)" /></linearGradient></defs>
    {#each circuits as d, i (i)}
      <path class="fond" {d} /><path class={['plein', { pret: prets[i] || gagne, rate: erreur !== '' }]} {d} pathLength="1" />
      <circle class={[{ pret: prets[i], rate: erreur !== '' }]} cx={geo.noeuds[i].x} cy={geo.noeuds[i].y} r="9" />
    {/each}
    {#if geo.w}
      <g transform={geo.etroit ? `translate(${geo.w / 2} ${balle.y}) rotate(90) scale(${balle.l / 149}) translate(-80 -78.5)` : `translate(${balle.x} ${balle.y}) scale(${balle.h / 149}) translate(-80 -4)`}>
        <path class="balle" fill="url(#{uid}v)" d="M80 16Q80 4 91 4C128 7 155 39 155 78.500S128 150 91 153Q80 153 80 141Z" />
        <path class="couture" d="M131 23Q90 79 131 137 101 79 131 23Z" />
      </g>
    {/if}
  </svg>

  <form onsubmit={envoyer}>
    <h1>TeNNet</h1>
    <label for="identifiant">Identifiant</label>
    <div class="champ" data-noeud><input id="identifiant" autocomplete="username" autocapitalize="none" spellcheck="false" required maxlength="64" bind:value={identifiant} oninput={() => (erreur = '')} /></div>
    <label for="passe">Mot de passe</label>
    <div class="champ" data-noeud>
      <input id="passe" type={visible ? 'text' : 'password'} autocomplete="current-password" required maxlength="256" bind:value={passe} oninput={() => (erreur = '')} aria-invalid={erreur !== ''} aria-describedby="erreur" />
      <button type="button" class="voir" aria-pressed={visible} onclick={() => (visible = !visible)}>{visible ? 'cacher' : 'voir'}</button>
    </div>
    <p id="erreur" role="alert">{erreur}</p>
    <div class="envoi" data-noeud><Bouton type="submit" {occupe}>Se connecter</Bouton></div>
    <p class="aide">Démonstration sur données fictives. <button type="button" onclick={() => { identifiant = 'demo'; passe = 'demo'; erreur = ''; }}>Remplir pour moi</button></p>
  </form>
</div>

<style>
  .page { position: relative; min-height: 100dvh; display: grid; align-items: center; overflow: hidden; }
  .dessin { position: absolute; inset: 0; pointer-events: none; }
  .fond, .plein { fill: none; stroke-width: 5; stroke-linejoin: round; } .fond { stroke: var(--trait); }
  .plein { stroke: var(--vert); stroke-dasharray: 1 1; stroke-dashoffset: 1; transition: stroke-dashoffset 0.75s cubic-bezier(0.5, 0, 0.1, 1), stroke 0.2s; } .plein.pret { stroke-dashoffset: 0; }
  .plein.rate, circle.rate { stroke: var(--perte); }
  circle { fill: var(--fond); stroke: var(--encre2); stroke-width: 4; transition: fill 0.25s, stroke 0.25s; } circle.pret { fill: var(--vert); stroke: var(--vert); } circle.pret.rate { fill: var(--perte); stroke: var(--perte); }
  .couture { fill: var(--fond); transition: opacity 0.2s; }
  .balle { transition: transform 0.72s cubic-bezier(0.6, 0, 0.3, 1); transform-box: fill-box; transform-origin: 60% 50%; }
  .gagne .balle { transform: scale(10); } .gagne .couture { opacity: 0; } .gagne form { opacity: 0; transition: opacity 0.25s 0.25s; }
  form { position: relative; width: min(400px, 100%); margin-left: clamp(16px, 9vw, 150px); }
  h1 { font: 900 clamp(5rem, 9vw, 8.6rem)/0.9 var(--affiche); margin: 0 0 34px -5px; letter-spacing: -0.01em; }
  label { display: block; font-weight: 600; margin: 0 0 7px; }
  .champ { position: relative; display: flex; background: var(--creux); border-radius: 5px; margin-bottom: 20px; margin-right: 9px; box-shadow: inset 0 0 0 2px transparent; transition: box-shadow 0.2s; }
  .champ:focus-within { box-shadow: inset 0 0 0 2px var(--vert); }
  input { flex: 1; min-width: 0; height: 54px; border: 0; background: none; padding: 0 16px; font-size: 1.12rem; outline: 0; } input:autofill { -webkit-text-fill-color: var(--encre); box-shadow: inset 0 0 0 60px var(--creux); caret-color: var(--encre); }
  .voir { border: 0; background: none; color: var(--encre2); font-weight: 600; padding: 0 22px 0 12px; }
  #erreur { min-height: 1.6em; margin: -10px 0 8px; color: var(--perte); font-weight: 600; }
  .envoi { display: inline-block; margin-right: 9px; } .envoi :global(button) { min-height: 54px; font-size: 1.12rem; padding: 0 44px 0 26px; }
  .aide { margin-top: 26px; color: var(--encre2); } .aide button { border: 0; background: none; padding: 6px 0; font-weight: 700; color: var(--encre); text-decoration: underline; text-decoration-thickness: 2px; text-underline-offset: 4px; }
  @media (max-width: 819px) { .page { align-items: start; padding: 9vh 16px 46vw; min-height: 100dvh; } form { margin: 0; width: calc(100% - 44px); } }
</style>
