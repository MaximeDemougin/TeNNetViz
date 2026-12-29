<script>
  // L'argent pour de vrai : ce qu'il reste une fois les frais payes, le solde, et
  // ce qui y est entre ou sorti. Rien ici ne depend des filtres, sauf la saison.
  import Caisse from '../composants/Caisse.svelte';
  import Tete from '../composants/Tete.svelte';
</script>

<div class="tout">
  <Tete titre="Bankroll" filtres={false} />
  <Caisse />
</div>
