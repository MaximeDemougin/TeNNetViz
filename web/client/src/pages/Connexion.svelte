<script>
  import Bouton from '../composants/Bouton.svelte';
  import Marque from '../composants/Marque.svelte';
  import { connecter } from '../lib/api.js';

  let { entrer } = $props();
  let identifiant = $state(''), passe = $state(''), erreur = $state(''), occupe = $state(false), visible = $state(false), page = $state();

  async function envoyer(e) {
    e.preventDefault();
    if (occupe) return;
    erreur = ''; occupe = true;
    try {
      await entrer(await connecter(identifiant, passe));
    } catch (x) {
      erreur = x.message; occupe = false;
      page.querySelector(x.statut === 401 ? '#passe' : 'button[type=submit]')?.focus();
    }
  }
</script>

<div class="page" bind:this={page}>
  <form onsubmit={envoyer}>
    <h1><Marque taille={64} />TeNNet</h1>
    <label for="identifiant">Identifiant</label>
    <div class="champ"><input id="identifiant" autocomplete="username" autocapitalize="none" spellcheck="false" required maxlength="64" bind:value={identifiant} oninput={() => (erreur = '')} /></div>
    <label for="passe">Mot de passe</label>
    <div class="champ">
      <input id="passe" type={visible ? 'text' : 'password'} autocomplete="current-password" required maxlength="256" bind:value={passe} oninput={() => (erreur = '')} aria-invalid={erreur !== ''} aria-describedby="erreur" />
      <button type="button" class="voir" aria-pressed={visible} onclick={() => (visible = !visible)}>{visible ? 'cacher' : 'voir'}</button>
    </div>
    <p id="erreur" role="alert">{erreur}</p>
    <Bouton type="submit" {occupe}>Se connecter</Bouton>
    <p class="aide">Démonstration sur données fictives. <button type="button" onclick={() => { identifiant = 'demo'; passe = 'demo'; erreur = ''; }}>Remplir pour moi</button></p>
  </form>
</div>

<style>
  .page { min-height: 100dvh; display: grid; place-items: center; padding: 24px 16px 8vh; }
  form { width: min(400px, 100%); }
  h1 { display: flex; align-items: center; gap: 16px; font: 300 2.9rem/1 var(--texte); letter-spacing: -0.02em; margin-bottom: 36px; }
  label { display: block; color: var(--encre2); margin: 0 0 7px; }
  .champ { display: flex; background: var(--plan); border-radius: 14px; margin-bottom: 20px; box-shadow: inset 0 0 0 1px var(--trait); transition: box-shadow 0.15s; }
  .champ:focus-within { box-shadow: inset 0 0 0 1.5px var(--encre); }
  .champ:has([aria-invalid='true']) { box-shadow: inset 0 0 0 1.5px var(--perte); }
  input { flex: 1; min-width: 0; height: 50px; border: 0; background: none; padding: 0 18px; border-radius: 14px; font-size: 1.12rem; outline: 0; } input:autofill { -webkit-text-fill-color: var(--encre); box-shadow: inset 0 0 0 60px var(--plan); caret-color: var(--encre); }
  .voir { border: 0; background: none; color: var(--encre2); padding: 0 18px 0 12px; }
  #erreur { min-height: 1.6em; margin: -10px 0 8px; color: var(--perte); }
  form > :global(button) { width: 100%; min-height: 48px; font-size: 1.05rem; }
  .aide { margin-top: 24px; color: var(--encre2); } .aide button { border: 0; background: none; padding: 6px 0; color: var(--encre); text-decoration: underline; text-decoration-thickness: 1px; text-underline-offset: 4px; }
</style>
