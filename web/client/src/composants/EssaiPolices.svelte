<script>
  // PROVISOIRE : le temps de choisir la police, sur le vrai site. Une fois le
  // choix fait, ce composant s'en va, avec les deux autres polices.
  import Choix from './Choix.svelte';
  import { garder } from '../lib/garde.js';
  const POLICES = [{ v: 'outfit', nom: 'Outfit' }, { v: 'urbanist', nom: 'Urbanist' }, { v: 'nunito', nom: 'Nunito' }];
  const retenue = document.documentElement.dataset.police;
  let police = $state(POLICES.some((p) => p.v === retenue) ? retenue : 'outfit');
  function changer(v) { police = v; document.documentElement.dataset.police = v; garder('police', v); }
</script>

<div><span>Police</span><Choix nom="Police" valeur={police} {changer} options={POLICES} /></div>

<style>
  div { position: fixed; z-index: 30; left: 50%; bottom: 14px; transform: translateX(-50%); display: flex; align-items: center; gap: 12px; padding: 4px 4px 4px 16px; border-radius: 99px; background: var(--plan); color: var(--encre2); box-shadow: 0 0 0 1px var(--trait), 0 8px 24px rgb(0 0 0 / 0.25); }
  div :global(.choix) { box-shadow: none; }
  @media (max-width: 720px) { span { display: none; } div { padding: 3px; } }
</style>
