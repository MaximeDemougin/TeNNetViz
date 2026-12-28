<script>
  // PROVISOIRE : le temps de choisir la police, sur le vrai site. Une fois le
  // choix fait, ce composant s'en va, avec les trois autres polices.
  import Choix from './Choix.svelte';
  import { garder } from '../lib/garde.js';
  let police = $state(document.documentElement.dataset.police || 'gabarito');
  function changer(v) { police = v; document.documentElement.dataset.police = v; garder('police', v); }
</script>

<div><span>Police</span><Choix nom="Police" valeur={police} {changer} options={[{ v: 'gabarito', nom: 'Gabarito' }, { v: 'rubik', nom: 'Rubik' }, { v: 'nunito', nom: 'Nunito' }, { v: 'sora', nom: 'Sora' }]} /></div>

<style>
  div { position: fixed; z-index: 30; left: 50%; bottom: 16px; transform: translateX(-50%); display: flex; align-items: center; gap: 12px; padding: 7px 8px 7px 18px; border-radius: 99px; background: var(--encre); color: var(--fond); font-weight: 700; box-shadow: 0 10px 34px rgb(0 0 0 / 0.38); }
  @media (max-width: 720px) { span { display: none; } div { padding: 5px; } }
</style>
