<script>
  import Bascule from '../composants/Bascule.svelte';
  import Icone from '../composants/Icone.svelte';
  import { etat } from '../lib/etat.svelte.js';
  import { COLONNES_PARIS, exporter } from '../lib/exporter.js';
  import { heure, nombre, pluriel } from '../lib/format.js';
  import { DERRIERE } from '../lib/pages.js';
  let dit = $state('');
  async function sortir() { dit = await exporter('paris.csv', COLONNES_PARIS, etat.retenus); setTimeout(() => (dit = ''), 2500); }
</script>

<div class="page">
  <h1>Plus</h1>
  <ul class="liste">{#each DERRIERE as p (p.cle)}<li><a href="#{p.cle}"><span>{p.nom}<small>{#if p.cle === 'sante' && etat.alertes.length}<span class="a">{pluriel(etat.alertes.length, 'point')} à vérifier</span>{:else}{p.dit}{/if}</small></span><Icone nom="droite" taille={17} /></a></li>{/each}</ul>
  <section><h2>Réglages</h2>
    <Bascule allume={etat.unites} changer={() => etat.basculerUnites()}>Masquer les euros</Bascule>
    <button type="button" class="reg" onclick={() => etat.charger()}><span>Actualiser</span><span class="discret">{etat.occupe ? 'lecture…' : `lu à ${heure(etat.maintenant - etat.ecoule)}`}</span></button>
    <button type="button" class="reg" disabled={!etat.retenus.length} onclick={sortir}><span>Exporter les paris</span><span class="discret">{dit || pluriel(etat.retenus.length, 'ligne')}</span></button>
    <button type="button" class="reg" onclick={() => etat.sortir()}><span>Se déconnecter</span><span class="discret">{etat.nom}{!etat.unites && etat.suivi.bankroll ? `, ${nombre(etat.suivi.bankroll)} €` : ''}</span></button></section>
</div>

<style>
  .liste a { display: flex; align-items: center; justify-content: space-between; min-height: 78px; border-top: 1px solid var(--trait); text-decoration: none; font-size: 19px; font-weight: 500; letter-spacing: -0.01em; } .liste li:last-child a { border-bottom: 1px solid var(--trait); } small { display: block; font-size: 15.500px; font-weight: 400; letter-spacing: 0; } .liste :global(svg) { color: var(--e2); transition: translate 0.3s var(--souple); } .liste a:hover :global(svg) { translate: 4px; }
  h2 { margin-bottom: 8px; } .reg { display: flex; justify-content: space-between; align-items: center; gap: 14px; width: 100%; min-height: 48px; }
</style>
