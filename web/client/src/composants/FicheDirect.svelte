<script>
  import DirectCorps from './DirectCorps.svelte';
  import Feuille from './Feuille.svelte';
  let { match, fermer } = $props();
</script>

<Feuille nom="{match.joueurs[0].nom} contre {match.joueurs[1].nom}, en direct" haut={match.event_id} serre {fermer}><DirectCorps {match} /></Feuille>
