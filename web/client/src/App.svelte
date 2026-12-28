<script>
  import { onMount } from 'svelte';
  import Barre from './composants/Barre.svelte';
  import Bouton from './composants/Bouton.svelte';
  import { accueil, deconnecter, session } from './lib/api.js';
  import { garder, lireGarde } from './lib/garde.js';
  import Accueil from './pages/Accueil.svelte';
  import Connexion from './pages/Connexion.svelte';

  let arrivee = $state(false), etat = $state('attente'), demo = $state(false), vue = $state.raw(null), panne = $state('');
  let reglages = { saison: null, unites: lireGarde('unites') === '1' };
  let theme = $state(document.documentElement.dataset.theme || (matchMedia('(prefers-color-scheme: light)').matches ? 'jour' : 'nuit'));
  const CADENCE = 60_000;
  let demande = 0;

  async function charger(change = {}) {
    reglages = { ...reglages, ...change };
    garder('unites', reglages.unites ? '1' : '0');
    const moi = ++demande;
    try {
      const recu = await accueil(reglages);
      // Deux clics rapides : seule la derniere reponse compte.
      if (moi === demande) { vue = recu; panne = ''; }
    } catch (x) {
      if (moi !== demande) return;
      if (x.statut === 401) { etat = 'dehors'; vue = null; } else panne = x.message;
    }
  }
  async function entrer(s) { demo = s.demo; arrivee = etat === 'dehors'; await charger(); etat = 'dedans'; scrollTo(0, 0); }
  async function sortir() { await deconnecter().catch(() => {}); vue = null; etat = 'dehors'; }
  function changerTheme() {
    theme = theme === 'jour' ? 'nuit' : 'jour';
    document.documentElement.dataset.theme = theme;
    garder('theme', theme);
  }
  onMount(() => {
    session().then((s) => (s.connecte ? entrer(s) : ((demo = s.demo), (etat = 'dehors')))).catch((x) => { panne = x.message; etat = 'dedans'; });
    // Rien ne se recharge dans un onglet qu'on ne regarde pas.
    const rythme = setInterval(() => etat === 'dedans' && !document.hidden && charger(), CADENCE);
    return () => clearInterval(rythme);
  });
</script>

{#if etat === 'dehors'}
  <Connexion {entrer} />
{:else if etat === 'dedans'}
  <Barre {vue} {demo} {theme} changer={charger} {changerTheme} {sortir} />
  {#if panne}<div class="panne" role="alert"><p>{panne}</p><Bouton onclick={() => charger()}>Réessayer</Bouton></div>{/if}
  {#if vue}<Accueil {vue} />{/if}
  <!-- La balle a rempli l'ecran : elle s'efface sur la page. -->
  {#if arrivee}<div class="voile" aria-hidden="true" onanimationend={() => (arrivee = false)}></div>{/if}
{/if}

<style>
  .voile { position: fixed; inset: 0; z-index: 50; pointer-events: none; opacity: 0; background: linear-gradient(var(--logo-haut), var(--logo-bas)); animation: effacer 0.55s ease-out; }
  @keyframes effacer { from { opacity: 1; } to { opacity: 0; } }
  .panne { display: flex; flex-wrap: wrap; align-items: center; gap: 18px; padding: 16px 36px; background: var(--plan); border-left: 6px solid var(--perte); font-weight: 600; }
</style>
