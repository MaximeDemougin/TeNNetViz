<script>
  import { onMount, tick } from 'svelte';
  import Annonces from './composants/Annonces.svelte';
  import Bulle from './composants/Bulle.svelte';
  import Fiche from './composants/Fiche.svelte';
  import Menu from './composants/Menu.svelte';
  import { session } from './lib/api.js';
  import { etat } from './lib/etat.svelte.js';
  import { vides } from './lib/filtre.svelte.js';
  import { calme } from './lib/mouvement.js';
  import { CLES, NOMS } from './lib/pages.js';
  import AVenir from './pages/AVenir.svelte';
  import Calendrier from './pages/Calendrier.svelte';
  import Connexion from './pages/Connexion.svelte';
  import Dashboard from './pages/Dashboard.svelte';
  import Direct from './pages/Direct.svelte';
  import EnJeu from './pages/EnJeu.svelte';
  import Joueurs from './pages/Joueurs.svelte';
  import Modele from './pages/Modele.svelte';
  import Paris from './pages/Paris.svelte';
  import Risque from './pages/Risque.svelte';
  import Sante from './pages/Sante.svelte';

  const PAGES = { dashboard: Dashboard, 'en-jeu': EnJeu, 'a-venir': AVenir, direct: Direct, paris: Paris, calendrier: Calendrier, joueurs: Joueurs, modele: Modele, risque: Risque, sante: Sante };
  const Page = $derived(PAGES[etat.page]), CADENCE = 60_000;
  /** Les filtres voyagent avec l'historique : « retour » defait le dernier. */
  const noter = () => { try { history.replaceState($state.snapshot(etat.f), ''); } catch { /* cadre sans historique */ } };
  let visee = etat.page;
  function aller(e) {
    if (e?.state?.filtres) etat.f = { ...vides(), ...e.state }; else noter();
    const c = location.hash.slice(1), p = CLES.includes(c) ? c : 'dashboard';
    if (p === visee) return;
    visee = p;
    const passer = async () => { etat.page = p; etat.fiche = null; await tick(); scrollTo(0, 0); };
    if (document.startViewTransition && !calme && !document.hidden && etat.acces === 'dedans') { const t = document.startViewTransition(passer); for (const p of [t.ready, t.finished]) p.catch(() => {}); } else passer();
  }
  onMount(() => {
    aller(); addEventListener('popstate', aller); addEventListener('hashchange', aller);
    session().then((s) => (s.connecte ? etat.entrer(s) : ((etat.demo = s.demo), (etat.acces = 'dehors')))).catch((x) => { etat.panne = x.message; etat.acces = 'panne'; });
    // Rien ne se recharge dans un onglet qu'on ne regarde pas.
    const rythme = setInterval(() => { if (etat.acces === 'dedans' && !document.hidden) { etat.battre(); etat.suivreDirect(); } }, CADENCE), horloge = setInterval(() => etat.tic(), 20_000);
    return () => { clearInterval(rythme); clearInterval(horloge); removeEventListener('popstate', aller); removeEventListener('hashchange', aller); };
  });
  $effect(() => { if (etat.acces === 'dedans') etat.suivreDirect(); });
  $effect(() => { document.title = etat.acces === 'dedans' ? `${NOMS[etat.page]}, TeNNet` : 'TeNNet'; });
  const reessayer = () => (etat.acces === 'panne' ? location.reload() : etat.charger());
</script>

{#if etat.acces === 'dehors'}
  <Connexion />
{:else if etat.acces !== 'attente'}
  {#if etat.acces === 'dedans'}<Menu />{/if}
  <main class={{ large: true, seule: etat.acces === 'panne' }}><div>
    {#if etat.panne}<p class="panne" role="alert">{etat.panne}<button type="button" class="bt" onclick={reessayer}>Réessayer</button></p>{/if}
    {#if etat.acces === 'dedans'}<Page />{#if etat.demo}<p class="demo">Joueurs, cotes et montants inventés</p>{/if}{/if}
  </div></main>
  {#if etat.fiche}<Fiche sujet={etat.fiche} />{/if}
  <Annonces />
  <Bulle />
{/if}

<style>
  main { margin-left: 240px; padding: 28px 36px 48px; } main > div { max-width: 920px; margin: 0 auto; } .large > div { max-width: 1560px; } .seule { margin: 0; } .panne { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 12px; padding: 12px 12px 12px 18px; margin-bottom: 14px; background: color-mix(in srgb, var(--rouge) 15%, transparent); border-radius: 14px; font-weight: 600; } .demo { color: var(--e3); text-align: center; margin-top: 30px; font-size: 15px; }
  @media (max-width: 900px) { main { margin: 0; padding: 16px 16px calc(96px + env(safe-area-inset-bottom)); } }
</style>
