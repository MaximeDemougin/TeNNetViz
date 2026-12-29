<script>
  // Mon mot de passe, et d'ou je suis connecte.
  import Feuille from './Feuille.svelte';
  import NouveauPasse from './NouveauPasse.svelte';
  import * as api from '../lib/api.js';
  import { etat } from '../lib/etat.svelte.js';
  import { NBSP } from '../lib/format.js';
  let { fermer } = $props();
  let c = $state.raw(null), change = $state(false), dit = $state(''), erreur = $state('');
  const suivre = (p) => p.then((r) => { c = r; erreur = ''; }).catch((x) => { if (x.statut === 401) { fermer(); etat.sortir(false); } else erreur = x.message; });
  $effect(() => { suivre(api.compte()); });
  function ilya(s) { const m = Math.round((Date.now() / 1000 - s) / 60); return m < 15 ? 'à l’instant' : m < 60 ? `il y a ${m}${NBSP}min` : m < 1440 ? `il y a ${Math.round(m / 60)}${NBSP}h` : `il y a ${Math.round(m / 1440)}${NBSP}j`; }
  const jour = (s) => new Date(s * 1000).toLocaleDateString('fr-FR', { day: 'numeric', month: 'long' });
</script>

<Feuille nom="Mon compte" {fermer}>
  <h2>{etat.nom}</h2>
  {#if erreur}<p class="r" role="alert">{erreur}</p>{/if}
  {#if c}
    <p class="sous">{c.emails.join(', ') || 'Aucune adresse : pas de code possible'}</p>
    <h3>Mot de passe</h3>
    {#if change}<NouveauPasse nom={etat.nom} actuel={!!c.passe_le && !c.frais} min={c.passe_min} fait={(r) => { c = r; change = false; dit = 'Changé. Tes autres appareils sont déconnectés.'; }} /><button type="button" class="bt plein" onclick={() => (change = false)}>Annuler</button>
    {:else}<div class="l"><p role="status">{dit || (c.passe_le ? `Changé le ${jour(c.passe_le)}` : 'Aucun : tu entres par un code')}</p><button type="button" class="bt" onclick={() => { change = true; dit = ''; }}>{c.passe_le ? 'Changer' : 'Choisir'}</button></div>{/if}
    <h3>Appareils connectés</h3>
    <ul>{#each c.appareils as a (a.id)}<li class="l"><p>{a.nom}<small>{a.ici ? 'cet appareil' : ilya(a.vu)}</small></p>{#if !a.ici}<button type="button" class="bt" aria-label="Déconnecter {a.nom}" onclick={() => suivre(api.deconnecterAppareil(a.id))}>Déconnecter</button>{/if}</li>{/each}</ul>
    {#if c.appareils.length > 2}<button type="button" class="bt plein" onclick={() => suivre(api.deconnecterAppareil(null))}>Déconnecter tous les autres</button>{/if}
  {/if}
</Feuille>

<style>
  h2 { font-size: 24px; padding-right: 50px; overflow-wrap: anywhere; } .sous { color: var(--e2); overflow-wrap: anywhere; } h3 { margin: 30px 0 10px; font-size: 17px; font-weight: 600; } .l { display: flex; align-items: center; justify-content: space-between; gap: 14px; min-height: 58px; } .l + .l { border-top: 1px solid var(--voile1); } small { display: block; } .plein { width: 100%; margin-top: 12px; } .r { color: var(--rouge); }
</style>
