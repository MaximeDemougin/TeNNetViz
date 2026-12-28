<script>
  // La fiche, par-dessus : au telephone, ou depuis une autre page.
  import Feuille from './Feuille.svelte';
  import FicheCorps from './FicheCorps.svelte';
  import { etat } from '../lib/etat.svelte.js';
  let { sujet } = $props();
  const nom = $derived('a' in sujet && 'b' in sujet ? `${sujet.a.nom} contre ${sujet.b.nom}` : `${sujet.joueur} contre ${sujet.adverse}`);
</script>

<Feuille {nom} haut={sujet} fermer={() => (etat.fiche = null)} serre><FicheCorps {sujet} /></Feuille>
