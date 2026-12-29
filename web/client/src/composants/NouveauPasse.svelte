<script>
  // Choisir un mot de passe. L'actuel ne se demande que s'il le faut : pas juste
  // apres un code recu par email, c'est ce qui sert de « mot de passe oublie ».
  import { changerDePasse } from '../lib/api.js';
  let { nom = '', actuel = false, min = 12, fait, texte = 'Enregistrer' } = $props();
  let vieux = $state(''), neuf = $state(''), visible = $state(false), erreur = $state(''), occupe = $state(false), boite;
  const manque = $derived(min - neuf.length);
  async function envoyer(e) {
    e.preventDefault();
    if (occupe) return;
    erreur = ''; occupe = true;
    try { const c = await changerDePasse(neuf, vieux); vieux = neuf = ''; fait(c); }
    catch (x) { erreur = x.message; boite.querySelector(erreur.includes('actuel') ? '#vieux' : '#neuf')?.focus(); }
    finally { occupe = false; }
  }
</script>

<form onsubmit={envoyer} bind:this={boite}>
  <input class="cache" type="text" autocomplete="username" value={nom} tabindex="-1" aria-hidden="true" readonly />
  {#if actuel}<label for="vieux">Mot de passe actuel</label><div class="saisie"><input id="vieux" type={visible ? 'text' : 'password'} autocomplete="current-password" required maxlength="256" bind:value={vieux} oninput={() => (erreur = '')} /></div>{/if}
  <label for="neuf">Nouveau mot de passe</label>
  <div class="saisie"><input id="neuf" type={visible ? 'text' : 'password'} autocomplete="new-password" required minlength={min} maxlength="256" bind:value={neuf} oninput={() => (erreur = '')} aria-invalid={erreur !== ''} aria-describedby="dit" /><button type="button" aria-pressed={visible} onclick={() => (visible = !visible)}>{visible ? 'cacher' : 'voir'}</button></div>
  <p id="dit" class={{ r: erreur }} role={erreur ? 'alert' : undefined}>{erreur || (neuf && manque > 0 ? `Encore ${manque} caractère${manque > 1 ? 's' : ''}` : manque <= 0 ? 'Assez long' : `${min} caractères au moins. Trois ou quatre mots, c’est parfait.`)}</p>
  <button type="submit" class="valider" disabled={occupe}>{occupe ? 'Un instant…' : texte}</button>
</form>

<style> p { min-height: 26px; margin: -10px 0 12px; color: var(--e2); } .r { color: var(--rouge); } </style>
