<script>
  import { onMount, tick } from 'svelte';
  import Astuce from './composants/Astuce.svelte';
  import Annonces from './composants/Annonces.svelte';
  import Bulle from './composants/Bulle.svelte';
  import Fiche from './composants/Fiche.svelte';
  import Indices from './composants/Indices.svelte';
  import Menu from './composants/Menu.svelte';
  import { session } from './lib/api.js';
  import { etat } from './lib/etat.svelte.js';
  import { vides } from './lib/filtre.svelte.js';
  import { Geste, coup, gestes } from './lib/gestes.svelte.js';
  import { calme } from './lib/mouvement.js';
  import { CLES, NOMS, reservee, voisin as aCote } from './lib/pages.js';
  import AVenir from './pages/AVenir.svelte';
  import Calendrier from './pages/Calendrier.svelte';
  import Connexion from './pages/Connexion.svelte';
  import Dashboard from './pages/Dashboard.svelte';
  import Bankroll from './pages/Bankroll.svelte';
  import EnJeu from './pages/EnJeu.svelte';
  import Joueurs from './pages/Joueurs.svelte';
  import Modele from './pages/Modele.svelte';
  import Paris from './pages/Paris.svelte';
  import Risque from './pages/Risque.svelte';
  import Sante from './pages/Sante.svelte';
  import Supervision from './pages/Supervision.svelte';

  const PAGES = { dashboard: Dashboard, 'en-jeu': EnJeu, 'a-venir': AVenir, paris: Paris, calendrier: Calendrier, joueurs: Joueurs, modele: Modele, bankroll: Bankroll, risque: Risque, sante: Sante, supervision: Supervision };
  /** Une page reservee, demandee par son adresse : le dashboard a la place. */
  const cle = $derived(reservee(etat.page) && !etat.superviseur ? 'dashboard' : etat.page), voisin = (c, s) => aCote(c, s, etat.superviseur);
  const Page = $derived(PAGES[cle]), CADENCE = 60_000;
  /** Les filtres voyagent avec l'historique : « retour » defait le dernier. */
  const noter = () => { try { history.replaceState($state.snapshot(etat.f), ''); } catch { /* cadre sans historique */ } };
  let visee = etat.page;
  function aller(e) {
    if (e?.state?.filtres) etat.f = { ...vides(), ...e.state }; else noter();
    const c = location.hash.slice(1), p = CLES.includes(c) ? c : 'dashboard';
    if (p === visee) return;
    visee = p;
    const passer = async () => { g.dx = 0; etat.page = p; etat.fiche = null; await tick(); scrollTo(0, 0); };
    if (document.startViewTransition && !calme && !document.hidden && etat.acces === 'dedans') { const t = document.startViewTransition(passer); t.finished.catch(() => {}).then(() => delete document.documentElement.dataset.sens); t.ready.catch(() => {}); } else passer();
  }
  onMount(() => {
    aller(); addEventListener('popstate', aller); addEventListener('hashchange', aller);
    session().then((s) => (s.connecte ? etat.entrer(s) : ((etat.demo = s.demo), (etat.acces = 'dehors')))).catch((x) => { etat.panne = x.message; etat.acces = 'panne'; });
    // Rien ne se recharge dans un onglet qu'on ne regarde pas.
    const rythme = setInterval(() => { if (etat.acces === 'dedans' && !document.hidden) { etat.battre(); etat.suivreDirect(); } }, CADENCE), horloge = setInterval(() => etat.tic(), 20_000);
    return () => { clearInterval(rythme); clearInterval(horloge); removeEventListener('popstate', aller); removeEventListener('hashchange', aller); };
  });
  // L'ecran d'attente est dans la page, avant tout script ; ici on le range et on le ressort.
  $effect(() => { const a = document.getElementById('attente'); if (a) a.hidden = etat.acces !== 'attente'; });
  $effect(() => { if (etat.acces === 'dedans') etat.suivreDirect(); });
  $effect(() => { document.title = etat.acces === 'dedans' ? `${NOMS[cle]}, TeNNet` : 'TeNNet'; });
  // Au telephone : de cote, la page voisine ; vers le bas tout en haut, on relit.
  const g = new Geste(); let relit = $state(false);
  const tactiles = gestes(g, {
    peut: (s) => !!voisin(cle, s), passer: (s) => { document.documentElement.dataset.sens = s > 0 ? 'apres' : 'avant'; location.hash = voisin(cle, s).cle; },
    // Dans un cadre qui a toute la hauteur de la page, c'est le cadre qui defile : on ne prend rien.
    haut: () => scrollY <= 0 && !relit && document.documentElement.scrollHeight > innerHeight + 8, frein: 0.5,
    tirer: async (assez) => { if (!assez) return; relit = true; await Promise.all([etat.charger(), etat.suivreDirect(), new Promise((r) => setTimeout(r, 700))]); relit = false; coup(); },
  });
  const reessayer = () => (etat.acces === 'panne' ? location.reload() : etat.charger());
</script>

{#if etat.acces === 'dehors'}
  <Connexion />
{:else if etat.acces !== 'attente'}
  {#if etat.acces === 'dedans'}<Menu />{#if etat.relit}<p class="relit" role="status"><span class="cache">Relecture de la base</span></p>{/if}{/if}
  <main class={{ large: true, seule: etat.acces === 'panne' }} {@attach etat.acces === 'dedans' && tactiles}><div class={{ tenu: g.tenu }} style:transform={g.dx ? `translateX(${g.dx * 0.5}px)` : undefined}>
    {#if etat.panne}<p class="panne" role="alert">{etat.panne}<button type="button" class="bt" onclick={reessayer}>Réessayer</button></p>{/if}
    {#if etat.acces === 'dedans'}<Page />{#if etat.demo}<p class="demo">Joueurs, cotes et montants inventés</p>{/if}{/if}
  </div></main>
  {#if etat.fiche}<Fiche sujet={etat.fiche} />{/if}
  {#if etat.acces === 'dedans'}<Indices {g} voisin={(s) => voisin(cle, s)} charge={relit} /><Astuce />{/if}
  <Annonces />
  <Bulle />
{/if}

<style>
  main { margin-left: 240px; padding: 28px 36px 48px; } main > div { max-width: 920px; margin: 0 auto; } .large > div { max-width: 1560px; } /* La base se relit : un trait qui court en haut, et rien qui bouge dessous. */
  .relit { position: fixed; inset: 0 0 auto; z-index: 40; height: 3px; overflow: hidden; } .relit::after { content: ''; position: absolute; inset: 0 auto 0 0; width: 30%; border-radius: 99px; background: var(--balle); animation: courir 1.1s ease-in-out infinite; } @keyframes courir { from { transform: translateX(-100%); } to { transform: translateX(340%); } }
  .seule { margin: 0; } main > div { transition: transform 0.3s var(--souple); } main > .tenu { transition: none; } .panne { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 12px; padding: 12px 12px 12px 18px; margin-bottom: 14px; background: color-mix(in srgb, var(--rouge) 15%, transparent); border-radius: 14px; font-weight: 600; } .demo { color: var(--e3); text-align: center; margin-top: 30px; font-size: 15px; }
  @media (max-width: 900px) { /* Toute la hauteur : sous une page courte, le vide prend aussi les gestes. */ main { margin: 0; min-height: 100dvh; padding: 16px 16px calc(96px + env(safe-area-inset-bottom)); } }
</style>
