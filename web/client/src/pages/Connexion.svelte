<script>
  import Icone from '../composants/Icone.svelte';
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
    <h1><svg viewBox="0 0 160 157" width="60" height="60" aria-hidden="true"><g fill="none" stroke="#0cc39d" stroke-width="4"><path d="M58 41 67 58H76M37 57l15 9.500H76M17 77H76M37 97.500 52 87H76M58 111l9-16H76" /></g><g fill="none" stroke="#e6e8ec" stroke-width="3"><circle cx="55" cy="36" r="5.500" /><circle cx="31.500" cy="53.500" r="5.500" /><circle cx="10.500" cy="77" r="5.500" /><circle cx="32" cy="101" r="5.500" /><circle cx="55" cy="116" r="5.500" /></g><path fill="#12c79e" fill-rule="evenodd" d="M80 16Q80 4 91 4C128 7 155 39 155 78.500S128 150 91 153Q80 153 80 141ZM131 23Q90 79 131 137 101 79 131 23Z" /></svg>TeNNet</h1>
    <label for="identifiant">Identifiant</label>
    <div class="ch"><input id="identifiant" autocomplete="username" autocapitalize="none" spellcheck="false" required maxlength="64" bind:value={identifiant} oninput={() => (erreur = '')} /></div>
    <label for="passe">Mot de passe</label>
    <div class="ch"><input id="passe" type={visible ? 'text' : 'password'} autocomplete="current-password" required maxlength="256" bind:value={passe} oninput={() => (erreur = '')} aria-invalid={erreur !== ''} aria-describedby="erreur" /><button type="button" aria-pressed={visible} onclick={() => (visible = !visible)}>{visible ? 'cacher' : 'voir'}</button></div>
    <p id="erreur" role="alert">{#if erreur}<Icone nom="alerte" />{erreur}{/if}</p>
    <button type="submit" class="ok" disabled={occupe}>{occupe ? 'Un instant…' : 'Se connecter'}</button>
    {#if etat.demo}<p class="aide">Démonstration sur données inventées. <button type="button" onclick={() => { identifiant = 'demo'; passe = 'demo'; erreur = ''; }}>Remplir pour moi</button></p>{/if}
  </form>
</div>

<style>
  .page-c { min-height: 100dvh; display: grid; place-items: center; padding: 24px 16px 8vh; } form { width: min(380px, 100%); }
  h1 { display: flex; align-items: center; justify-content: center; gap: 14px; font-size: 40px; margin-bottom: 34px; } label { display: block; color: var(--e2); margin-bottom: 6px; }
  .ch { display: flex; border: 1px solid var(--trait2); border-radius: 10px; background: #1b1d24; margin-bottom: 18px; } .ch:focus-within { border-color: var(--vert); } .ch:has([aria-invalid='true']) { border-color: var(--rouge); } input { flex: 1; height: 48px; padding: 0 14px; border: 0; background: none; outline: 0; border-radius: 10px; font-size: 17px; } input:autofill { -webkit-text-fill-color: var(--encre); box-shadow: inset 0 0 0 60px #1b1d24; caret-color: var(--encre); } .ch button { color: var(--e2); padding: 0 14px; }
  #erreur { display: flex; align-items: center; gap: 8px; min-height: 26px; margin: -8px 0 8px; color: #f47a79; }
  .ok { width: 100%; height: 48px; border-radius: 10px; background: var(--vert); color: #071814; font-weight: 700; font-size: 17px; text-align: center; } .ok:hover:not(:disabled) { filter: brightness(1.08); } .aide { margin-top: 20px; color: var(--e2); text-align: center; } .aide button { color: var(--encre); text-decoration: underline; text-underline-offset: 4px; min-height: 40px; }
</style>
