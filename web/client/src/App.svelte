<script>
  import { onMount } from 'svelte';
  import Fiche from './composants/Fiche.svelte';
  import Icone from './composants/Icone.svelte';
  import Menu from './composants/Menu.svelte';
  import { session } from './lib/api.js';
  import { etat } from './lib/etat.svelte.js';
  import { CLES, MENU } from './lib/pages.js';
  import AVenir from './pages/AVenir.svelte';
  import Calendrier from './pages/Calendrier.svelte';
  import Connexion from './pages/Connexion.svelte';
  import Dashboard from './pages/Dashboard.svelte';
  import Direct from './pages/Direct.svelte';
  import EnCours from './pages/EnCours.svelte';
  import Historique from './pages/Historique.svelte';
  import Joueurs from './pages/Joueurs.svelte';
  import Modele from './pages/Modele.svelte';
  import Risque from './pages/Risque.svelte';
  import Sante from './pages/Sante.svelte';

  const PAGES = { dashboard: Dashboard, 'paris-en-cours': EnCours, 'matchs-a-venir': AVenir, 'en-direct': Direct, historique: Historique, calendrier: Calendrier, joueurs: Joueurs, modele: Modele, risque: Risque, sante: Sante };
  const Page = $derived(PAGES[etat.page]), titre = $derived(MENU.flatMap((g) => g.pages).find((p) => p.cle === etat.page).nom);
  const CADENCE = 60_000;
  function aller() { const c = location.hash.slice(1), p = CLES.includes(c) ? c : 'dashboard'; if (p !== etat.page) { etat.page = p; etat.menu = false; scrollTo(0, 0); } }
  onMount(() => {
    aller(); addEventListener('hashchange', aller);
    session().then((s) => (s.connecte ? etat.entrer(s) : ((etat.demo = s.demo), (etat.acces = 'dehors')))).catch((x) => { etat.panne = x.message; etat.acces = 'panne'; });
    // Rien ne se recharge dans un onglet qu'on ne regarde pas.
    const rythme = setInterval(() => etat.acces === 'dedans' && !document.hidden && etat.battre(), CADENCE), horloge = setInterval(() => etat.tic(), 20_000);
    return () => { clearInterval(rythme); clearInterval(horloge); removeEventListener('hashchange', aller); };
  });
  $effect(() => { document.title = etat.acces === 'dedans' ? `${titre}, TeNNet` : 'TeNNet'; });
  const reessayer = () => (etat.acces === 'panne' ? location.reload() : etat.charger());
</script>

{#if etat.acces === 'dehors'}
  <Connexion />
{:else if etat.acces !== 'attente'}
  {#if etat.acces === 'dedans'}
    <div class="barre"><button type="button" aria-label="Menu et filtres" onclick={() => (etat.menu = true)}><Icone nom="menu" taille={22} /></button><b>{titre}</b>{#if etat.poses}<span>{etat.poses} {etat.poses > 1 ? 'filtres' : 'filtre'}</span>{/if}</div>
    <Menu />
  {/if}
  <main class={{ seule: etat.acces === 'panne' }}><div>
    {#if etat.panne}<p class="panne" role="alert"><Icone nom="alerte" taille={20} />{etat.panne}<button type="button" class="bt" onclick={reessayer}>Réessayer</button></p>{/if}
    {#if etat.acces === 'dedans'}<Page />{#if etat.demo}<p class="demo">Joueurs, cotes et montants inventés.</p>{/if}{/if}
  </div></main>
  {#if etat.fiche}{#key etat.fiche}<Fiche sujet={etat.fiche} />{/key}{/if}
{/if}

<style>
  main { margin-left: 252px; padding: 28px 42px 60px; } main > div { max-width: 1220px; margin: 0 auto; } .seule { margin-left: 0; } .barre { display: none; }
  .panne { display: flex; align-items: center; flex-wrap: wrap; gap: 12px; padding: 12px 16px; margin-bottom: 22px; border: 1px solid color-mix(in srgb, var(--rouge) 45%, transparent); background: rgb(240 96 95 / 0.1); border-radius: 10px; } .panne :global(svg) { color: var(--rouge); } .panne .bt { margin-left: auto; }
  .demo { color: var(--e3); text-align: center; margin-top: 40px; }
  @media (max-width: 1240px) { main { padding: 24px 26px 50px; } }
  @media (max-width: 900px) { main { margin: 0; padding: 18px 14px 40px; } .barre { display: flex; align-items: center; gap: 6px; position: sticky; top: 0; z-index: 20; height: 52px; padding: 0 14px 0 6px; background: rgb(16 17 22 / 0.96); border-bottom: 1px solid var(--trait); } .barre button { width: 46px; height: 46px; display: grid; place-items: center; } .barre b { font-size: 18px; } .barre span { margin-left: auto; color: #8be3cf; } }
</style>
