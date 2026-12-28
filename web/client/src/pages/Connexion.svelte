<script>
  import Logo from '../composants/Logo.svelte';
  import { connecter } from '../lib/api.js';
  import { etat } from '../lib/etat.svelte.js';
  let identifiant = $state(''), passe = $state(''), erreur = $state(''), occupe = $state(false), visible = $state(false), page;
  async function envoyer(e) {
    e.preventDefault();
    if (occupe) return;
    erreur = ''; occupe = true;
    try { await etat.entrer(await connecter(identifiant, passe)); }
    catch (x) { erreur = x.message; page.querySelector(x.statut === 401 ? '#passe' : 'button[type=submit]')?.focus(); }
    finally { occupe = false; }
  }
</script>

<div class="page-c" bind:this={page}>
  <form onsubmit={envoyer}>
    <h1><Logo taille={52} />TeNNet</h1>
    <label for="identifiant">Identifiant</label>
    <div class="ch"><input id="identifiant" autocomplete="username" autocapitalize="none" spellcheck="false" required maxlength="64" bind:value={identifiant} oninput={() => (erreur = '')} /></div>
    <label for="passe">Mot de passe</label>
    <div class="ch"><input id="passe" type={visible ? 'text' : 'password'} autocomplete="current-password" required maxlength="256" bind:value={passe} oninput={() => (erreur = '')} aria-invalid={erreur !== ''} aria-describedby="erreur" /><button type="button" aria-pressed={visible} onclick={() => (visible = !visible)}>{visible ? 'cacher' : 'voir'}</button></div>
    <p id="erreur" role="alert">{#if erreur}{erreur}{/if}</p>
    <button type="submit" class="ok" disabled={occupe}>{occupe ? 'Un instant…' : 'Se connecter'}</button>
    {#if etat.demo}<p class="aide">Démonstration sur données inventées. <button type="button" onclick={() => { identifiant = 'demo'; passe = 'demo'; erreur = ''; }}>Remplir pour moi</button></p>{/if}
  </form>
</div>

<style>
  .page-c { min-height: 100dvh; display: grid; place-items: center; padding: 24px 22px 10vh; } form { width: min(360px, 100%); animation: venir 0.7s var(--souple); }
  h1 { display: flex; align-items: center; gap: 15px; font-size: 40px; letter-spacing: -0.04em; margin-bottom: 40px; } label { display: block; color: var(--e2); margin-bottom: 7px; }
  .ch { display: flex; border-radius: 16px; background: var(--leve); margin-bottom: 20px; transition: background 0.2s; } .ch:focus-within { background: var(--leve2); } .ch:has([aria-invalid='true']) { box-shadow: 0 0 0 1.5px var(--rouge); } input { flex: 1; height: 54px; padding: 0 18px; border: 0; background: none; outline: 0; border-radius: 16px; font-size: 17px; } input:autofill { -webkit-text-fill-color: var(--encre); box-shadow: inset 0 0 0 60px var(--leve2); caret-color: var(--encre); } .ch button { color: var(--e2); padding: 0 18px; }
  #erreur { min-height: 26px; margin: -10px 0 8px; color: var(--rouge); } .ok { width: 100%; height: 54px; border-radius: 99px; background: var(--encre); color: var(--fond); font-weight: 600; font-size: 17px; text-align: center; transition: scale 0.25s var(--souple); } .ok:active { scale: 0.98; } .aide { margin-top: 26px; color: var(--e2); } .aide button { color: var(--encre); text-decoration: underline; text-underline-offset: 4px; min-height: 40px; }
</style>
