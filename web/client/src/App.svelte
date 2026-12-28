<script>
  import { onMount, tick } from 'svelte';
  import Fiche from './composants/Fiche.svelte';
  import Portes from './composants/Portes.svelte';
  import { session } from './lib/api.js';
  import { etat } from './lib/etat.svelte.js';
  import { calme } from './lib/mouvement.js';
  import { CLES, NOMS } from './lib/pages.js';
  import AVenir from './pages/AVenir.svelte';
  import Calendrier from './pages/Calendrier.svelte';
  import Connexion from './pages/Connexion.svelte';
  import Direct from './pages/Direct.svelte';
  import EnJeu from './pages/EnJeu.svelte';
  import Joueurs from './pages/Joueurs.svelte';
  import Modele from './pages/Modele.svelte';
  import Paris from './pages/Paris.svelte';
  import Plus from './pages/Plus.svelte';
  import Risque from './pages/Risque.svelte';
  import Saison from './pages/Saison.svelte';
  import Sante from './pages/Sante.svelte';

  const PAGES = { saison: Saison, 'en-jeu': EnJeu, 'a-venir': AVenir, direct: Direct, plus: Plus, paris: Paris, calendrier: Calendrier, joueurs: Joueurs, modele: Modele, risque: Risque, sante: Sante };
  const Page = $derived(PAGES[etat.page]), CADENCE = 60_000;
  /** Le chemin parcouru voyage avec l'historique : « retour » remonte d'un cran. */
  const noter = () => { try { history.replaceState($state.snapshot(etat.f), ''); } catch { /* cadre sans historique */ } };
  let visee = etat.page;
  function aller(e) {
    if (e?.state?.chemin) etat.f = e.state; else noter();
    const c = location.hash.slice(1), p = CLES.includes(c) ? c : 'saison';
    if (p === visee) return;
    visee = p;
    const passer = async () => { etat.page = p; etat.fiche = null; await tick(); scrollTo(0, 0); };
    if (document.startViewTransition && !calme && !document.hidden && etat.acces === 'dedans') document.startViewTransition(passer).finished.catch(() => {}); else passer();
  }
  onMount(() => {
    aller(); addEventListener('popstate', aller); addEventListener('hashchange', aller);
    session().then((s) => (s.connecte ? etat.entrer(s) : ((etat.demo = s.demo), (etat.acces = 'dehors')))).catch((x) => { etat.panne = x.message; etat.acces = 'panne'; });
    // Rien ne se recharge dans un onglet qu'on ne regarde pas.
    const rythme = setInterval(() => etat.acces === 'dedans' && !document.hidden && etat.battre(), CADENCE), horloge = setInterval(() => etat.tic(), 20_000);
    return () => { clearInterval(rythme); clearInterval(horloge); removeEventListener('popstate', aller); removeEventListener('hashchange', aller); };
  });
  $effect(() => { document.title = etat.acces === 'dedans' ? `${NOMS[etat.page]}, TeNNet` : 'TeNNet'; });
  const reessayer = () => (etat.acces === 'panne' ? location.reload() : etat.charger());
</script>

{#if etat.acces === 'dehors'}
  <Connexion />
{:else if etat.acces !== 'attente'}
  {#if etat.acces === 'dedans'}<Portes />{/if}
  <main>
    {#if etat.panne}<p class="panne" role="alert">{etat.panne}<button type="button" class="bt" onclick={reessayer}>Réessayer</button></p>{/if}
    {#if etat.acces === 'dedans'}<Page />{#if etat.demo}<p class="demo">Joueurs, cotes et montants inventés</p>{/if}{/if}
  </main>
  {#if etat.fiche}<Fiche sujet={etat.fiche} />{/if}
{/if}

<style>
  main { max-width: 920px; margin: 0 auto; padding: 22px 36px 80px; } .panne { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 12px; padding: 14px 14px 14px 22px; margin-bottom: 30px; background: rgb(244 125 118 / 0.13); border-radius: 20px; } .demo { color: var(--e3); text-align: center; margin-top: 64px; font-size: 15px; }
  @media (max-width: 900px) { main { padding: 26px 22px calc(110px + env(safe-area-inset-bottom)); } .demo { margin-top: 44px; } }
</style>
