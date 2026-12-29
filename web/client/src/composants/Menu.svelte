<script>
  // Le menu de gauche ; au telephone, une barre sous le pouce. Les reglages
  // s'ouvrent en touchant la bankroll.
  import { fly } from 'svelte/transition';
  import Bascule from './Bascule.svelte';
  import Feuille from './Feuille.svelte';
  import Gestes from './Gestes.svelte';
  import Icone from './Icone.svelte';
  import Logo from './Logo.svelte';
  import MonCompte from './MonCompte.svelte';
  import { argent, etat } from '../lib/etat.svelte.js';
  import { COLONNES_PARIS, exporter } from '../lib/exporter.js';
  import { tactile } from '../lib/gestes.svelte.js';
  import { heure, pluriel } from '../lib/format.js';
  import { calme } from '../lib/mouvement.js';
  import { MENU } from '../lib/pages.js';
  let compte = $state(false), regle = $state(false), feuille = $state(false), dit = $state(''), boite, liste = $state(), glisse = $state.raw(null), vise = $state(null);
  // Une pastille glisse d'une entree a l'autre, sous la souris.
  $effect(() => { const b = liste?.querySelector(`[href="#${vise ?? etat.page}"]`); glisse = b ? { y: b.offsetTop, h: b.offsetHeight } : null; });
  const n = $derived({ 'en-jeu': etat.suivi?.en_cours.length, 'a-venir': etat.occasions.length, direct: etat.direct?.en_cours.length, sante: etat.alertes.length }), bas = MENU[0].pages;
  /** Retoucher l'onglet ou l'on est : on remonte. */
  function remonter(e, cle) { if (cle !== etat.page) return; e.preventDefault(); scrollTo({ top: 0, behavior: calme ? 'auto' : 'smooth' }); }
  async function sortir() { dit = await exporter('paris.csv', COLONNES_PARIS, etat.retenus); setTimeout(() => (dit = ''), 2500); }
</script>

<svelte:window onpointerdown={(e) => regle && !boite?.contains(e.target) && (regle = false)} onkeydown={(e) => e.key === 'Escape' && (regle = false)} onhashchange={() => (feuille = regle = false)} />

{#snippet lien(p)}<a href="#{p.cle}" aria-current={etat.page === p.cle ? 'page' : undefined} onpointerenter={(e) => e.pointerType === 'mouse' && (vise = p.cle)}><Icone nom={p.icone} taille={18} />{p.nom}{#if n[p.cle]}<em class={p.cle}>{n[p.cle]}</em>{/if}</a>{/snippet}
{#snippet reglages()}
  <Bascule allume={etat.unites} changer={() => etat.basculerUnites()}>Masquer les euros</Bascule>
  <button type="button" class="reg" onclick={() => { etat.charger(); etat.suivreDirect(); }}>Actualiser<span>{etat.occupe ? 'lecture…' : `lu à ${heure(etat.maintenant - etat.ecoule)}`}</span></button>
  <button type="button" class="reg" disabled={!etat.retenus.length} onclick={sortir}>Exporter<span>{dit || pluriel(etat.retenus.length, 'pari')}</span></button>
  {#if !etat.demo}<button type="button" class="reg" onclick={() => { feuille = regle = false; compte = true; }}>Mon compte<span>{etat.nom}</span></button>{/if}
  <button type="button" class="reg" onclick={() => etat.sortir()}>Se déconnecter{#if etat.demo}<span>{etat.nom}</span>{/if}</button>
{/snippet}

<aside>
  <a class="logo" href="#dashboard"><Logo taille={32} />TeNNet</a>
  <nav aria-label="Pages" bind:this={liste} onpointerleave={() => (vise = null)}>{#if glisse}<i class={{ leger: vise && vise !== etat.page }} style:transform="translateY({glisse.y}px)" style:height="{glisse.h}px"></i>{/if}{#each MENU as g (g.nom)}{#if g.nom}<h4>{g.nom}</h4>{/if}{#each g.pages as p (p.cle)}{@render lien(p)}{/each}{/each}</nav>
  <div class="bas" bind:this={boite}>
    {#if regle}<div class="regle" transition:fly={{ y: 8, duration: 180 }}>{@render reglages()}</div>{/if}
    <button type="button" class="bank" aria-expanded={regle} aria-label="Réglages" onclick={() => (regle = !regle)}><small>{etat.unites ? 'Réglages' : 'Bankroll'}</small><b>{etat.unites ? 'Euros masqués' : etat.suivi?.bankroll ? argent(etat.suivi.bankroll, false, 0) : '—'}</b></button>
  </div>
</aside>
<nav class="pouce" aria-label="Pages principales">{#each bas as p (p.cle)}<a href="#{p.cle}" aria-current={etat.page === p.cle ? 'page' : undefined} onclick={(e) => remonter(e, p.cle)}><Icone nom={p.icone} taille={21} />{p.court ?? p.nom}{#if p.cle === 'direct' && n.direct}<i></i>{/if}</a>{/each}<button type="button" class={{ ici: !bas.some((p) => p.cle === etat.page) }} onclick={() => (feuille = true)}><Icone nom="menu" taille={21} />Menu{#if n.sante}<i class="al"></i>{/if}</button></nav>
{#if feuille}<Feuille nom="Menu" fermer={() => (feuille = false)}><div class="tel">{#each MENU.slice(1) as g (g.nom)}<h4>{g.nom}</h4>{#each g.pages as p (p.cle)}{@render lien(p)}{/each}{/each}<h4>Réglages</h4><div class="rt">{#if !etat.unites && etat.suivi?.bankroll}<p>Bankroll<b>{argent(etat.suivi.bankroll, false, 0)}</b></p>{/if}{@render reglages()}</div>{#if tactile}<h4>Gestes</h4><Gestes />{/if}</div></Feuille>{/if}
{#if compte}<MonCompte fermer={() => (compte = false)} />{/if}

<style>
  aside { position: fixed; inset: 0 auto 0 0; z-index: 20; width: 240px; background: var(--menu); padding: 28px 16px 20px; display: flex; flex-direction: column; overflow-y: auto; scrollbar-width: none; } .logo { display: flex; align-items: center; gap: 11px; font-size: 24px; font-weight: 700; padding: 0 12px 26px; letter-spacing: -0.02em; text-decoration: none; } .logo :global(svg) { transition: rotate 0.7s var(--souple); } .logo:hover :global(svg) { rotate: 180deg; }
  nav { display: grid; gap: 2px; position: relative; } h4 { margin: 0; font-size: 15px; font-weight: 400; color: var(--e3); padding: 26px 14px 8px; } nav > i { position: absolute; inset: 0 0 auto; border-radius: 14px; background: var(--leve); transition: transform 0.4s var(--souple), height 0.3s, background 0.2s; } nav > .leger { background: var(--choix); }
  aside nav a, .tel a { position: relative; display: flex; align-items: center; gap: 13px; height: 44px; white-space: nowrap; padding: 0 14px; border-radius: 14px; color: var(--e2); text-decoration: none; transition: color 0.2s; } nav a :global(svg), .tel a :global(svg) { color: var(--e3); transition: scale 0.35s var(--souple), color 0.2s; } aside nav a:hover { color: var(--encre); } aside nav a:hover :global(svg) { scale: 1.2; color: var(--encre); } aside nav a[aria-current], .tel a[aria-current] { color: var(--encre); font-weight: 600; } a[aria-current] :global(svg) { color: var(--marque) !important; }
  em { margin-left: auto; font-style: normal; color: var(--e3); font-weight: 400; } em.direct, em.sante { min-width: 24px; text-align: center; border-radius: 99px; font-size: 15px; font-weight: 600; padding: 1px 7px; } em.direct { background: color-mix(in srgb, var(--balle) 15%, transparent); color: var(--balle); } em.sante { background: color-mix(in srgb, var(--ambre) 15%, transparent); color: var(--ambre); }
  .bas { margin-top: auto; padding-top: 14px; position: sticky; bottom: 0; } .bank { width: 100%; border-radius: 14px; padding: 12px 14px; transition: background 0.2s; } .bank:hover, .bank[aria-expanded='true'] { background: var(--leve); } .bank small { display: block; } .bank b { font-size: 24px; font-weight: 700; white-space: nowrap; }
  .regle :global([role='switch']) { white-space: nowrap; gap: 8px; } .regle { position: absolute; inset: auto 0 calc(100% - 8px); background: var(--leve); border-radius: 14px; padding: 6px 12px; box-shadow: var(--ombre2); } .reg { display: flex; justify-content: space-between; align-items: center; gap: 8px; width: 100%; min-height: 44px; white-space: nowrap; } .reg span { color: var(--e2); font-size: 15px; overflow: hidden; text-overflow: ellipsis; }
  .pouce { display: none; } .tel h4 { padding: 14px 4px 6px; } .tel h4:first-child { padding-top: 0; } .tel a { height: 48px; margin-inline: -8px; font-size: 17px; } .rt { font-size: 16px; } .rt p { display: flex; justify-content: space-between; min-height: 42px; align-items: center; } .rt .reg { min-height: 48px; }
  @media (max-width: 900px) {
    aside { display: none; } .pouce { view-transition-name: pouce; position: fixed; inset: auto 0 0; z-index: 20; display: grid; grid-template-columns: repeat(5, 1fr); gap: 0; padding: 5px 6px calc(5px + env(safe-area-inset-bottom)); background: var(--menu); border-top: 1px solid var(--trait); }
    .pouce a, .pouce button { position: relative; display: grid; justify-items: center; align-content: center; gap: 3px; min-height: 54px; font-size: 13px; color: var(--e2); text-decoration: none; text-align: center; } .pouce [aria-current], .pouce .ici { color: var(--encre); } .pouce .ici :global(svg) { color: var(--marque); } .pouce i { position: absolute; top: 7px; left: calc(50% + 11px); width: 8px; height: 8px; border-radius: 50%; background: var(--balle); } .pouce .al { background: var(--ambre); }
  }
</style>
