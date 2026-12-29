<script>
  // Trois temps, un seul a la fois : qui, le code si l'appareil est nouveau, et un
  // mot de passe a soi si l'on n'en a pas encore.
  import Logo from '../composants/Logo.svelte';
  import NouveauPasse from '../composants/NouveauPasse.svelte';
  import { connecter, demanderUnCode, verifierLeCode } from '../lib/api.js';
  import { etat } from '../lib/etat.svelte.js';
  let etape = $state('qui'), identifiant = $state(''), passe = $state(''), code = $state(''), erreur = $state(''), occupe = $state(false), visible = $state(false), panne = $state(false), secours = $state(false), attente = $state(0), session = $state.raw(null), page;
  $effect(() => { if (attente <= 0) return; const t = setTimeout(() => attente--, 1000); return () => clearTimeout(t); });
  $effect(() => { if (etape === 'code') page.querySelector('#code')?.focus(); });
  async function tenter(f, champ) {
    if (occupe) return;
    erreur = ''; occupe = true;
    try { await f(); } catch (x) { erreur = x.message; page.querySelector(x.statut === 401 ? champ : 'button[type=submit]')?.focus(); } finally { occupe = false; }
  }
  async function suivre(r) {
    if (r.etape === 'code') { etape = 'code'; code = ''; panne = r.panne; attente = 30; passe = ''; }
    else if (r.passe === false) { session = r; etape = 'passe'; }
    else await etat.entrer(r);
  }
  const entrer = (e) => { e.preventDefault(); tenter(async () => suivre(await connecter(identifiant, passe)), '#passe'); };
  const demander = () => (identifiant.trim() ? tenter(async () => suivre(await demanderUnCode(identifiant)), '#identifiant') : ((erreur = 'Écris d’abord ton identifiant ou ton email.'), page.querySelector('#identifiant').focus()));
  const verifier = (e) => { e?.preventDefault(); tenter(async () => suivre(await verifierLeCode(code)), '#code'); };
  // Six chiffres, et c'est parti : rien a toucher, surtout quand le telephone les remplit.
  const taper = () => { erreur = ''; if (!secours && /^\d{6}$/.test(code.replace(/\s/g, ''))) verifier(); };
  const revenir = () => { etape = 'qui'; erreur = ''; code = ''; secours = false; };
</script>

<div class="page-c" bind:this={page}>
  {#if etape === 'qui'}<form onsubmit={entrer}>
    <h1><Logo taille={52} />TeNNet</h1>
    <label for="identifiant">Identifiant{etat.demo ? '' : ' ou email'}</label>
    <div class="saisie"><input id="identifiant" autocomplete="username" autocapitalize="none" spellcheck="false" required maxlength="254" bind:value={identifiant} oninput={() => (erreur = '')} /></div>
    <label for="passe">Mot de passe</label>
    <div class="saisie"><input id="passe" type={visible ? 'text' : 'password'} autocomplete="current-password" required maxlength="256" bind:value={passe} oninput={() => (erreur = '')} aria-invalid={erreur !== ''} aria-describedby="erreur" /><button type="button" aria-pressed={visible} onclick={() => (visible = !visible)}>{visible ? 'cacher' : 'voir'}</button></div>
    <p id="erreur" role="alert">{#if erreur}{erreur}{/if}</p>
    <button type="submit" class="valider" disabled={occupe}>{occupe ? 'Un instant…' : 'Se connecter'}</button>
    {#if etat.demo}<p class="aide">Démonstration sur données inventées. <button type="button" onclick={() => { identifiant = 'demo'; passe = 'demo'; erreur = ''; }}>Remplir pour moi</button></p>
    {:else}<button type="button" class="autre" disabled={occupe} onclick={demander}>Recevoir un code par email</button>{/if}
  </form>
  {:else if etape === 'code'}<form onsubmit={verifier}>
    <h1 class="petit">Regarde tes emails</h1>
    <p class="dit">Si ce compte existe, un code vient de partir à son adresse. Il marche dix minutes.</p>
    {#if panne}<p class="panne2" role="status">L’envoi d’emails est en panne : le code peut ne pas arriver. <button type="button" onclick={() => { secours = true; code = ''; }}>J’ai un code de secours</button></p>{/if}
    <label for="code">{secours ? 'Code de secours' : 'Code à six chiffres'}</label>
    <div class="saisie">{#if secours}<input id="code" class="long" autocomplete="off" autocapitalize="characters" spellcheck="false" required maxlength="32" bind:value={code} oninput={taper} aria-invalid={erreur !== ''} aria-describedby="erreur" />{:else}<input id="code" inputmode="numeric" autocomplete="one-time-code" required maxlength="9" bind:value={code} oninput={taper} aria-invalid={erreur !== ''} aria-describedby="erreur" />{/if}</div>
    <p id="erreur" role="alert">{#if erreur}{erreur}{/if}</p>
    <button type="submit" class="valider" disabled={occupe}>{occupe ? 'Un instant…' : 'Continuer'}</button>
    <button type="button" class="autre" disabled={occupe || attente > 0} onclick={demander}>{attente > 0 ? `Renvoyer un code dans ${attente} s` : 'Renvoyer un code'}</button>
    <button type="button" class="autre" onclick={revenir}>Revenir</button>
  </form>
  {:else}<div class="etape">
    <h1 class="petit">Choisis ton mot de passe</h1>
    <p class="dit">Celui de l’ancien site ne marche plus ici.</p>
    <NouveauPasse nom={session.nom} fait={() => etat.entrer(session)} texte="Enregistrer et entrer" />
    <button type="button" class="autre" onclick={() => etat.entrer(session)}>Plus tard, je garde les codes</button>
  </div>{/if}
</div>

<style>
  .page-c { min-height: 100dvh; display: grid; place-items: center; padding: 24px 22px 10vh; } form, .etape { width: min(360px, 100%); } .etape, form { animation: venir 0.7s var(--souple); }
  h1 { display: flex; align-items: center; gap: 15px; font-size: 40px; letter-spacing: -0.04em; margin-bottom: 40px; } 
  #code { font-size: 24px; letter-spacing: 0.3em; } .long { font-size: 17px !important; letter-spacing: 0.05em !important; }
  #erreur { min-height: 26px; margin: -10px 0 8px; color: var(--rouge); }  .autre { width: 100%; height: 50px; margin-top: 12px; border-radius: 99px; text-align: center; background: var(--leve); transition: background 0.2s; } .autre:hover { background: var(--leve2); } .autre:disabled { color: var(--e3); } .dit { color: var(--e2); margin-bottom: 24px; } .panne2 { color: var(--ambre); margin: -10px 0 22px; } h1.petit { font-size: 30px; margin-bottom: 14px; } .aide { margin-top: 26px; color: var(--e2); } .aide button { color: var(--encre); text-decoration: underline; text-underline-offset: 4px; min-height: 40px; }
</style>
