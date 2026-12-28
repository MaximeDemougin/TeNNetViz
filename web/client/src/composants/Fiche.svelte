<script>
  // La fiche, par-dessus : au telephone, ou depuis une autre page. Ouverte depuis une
  // liste, elle connait ses voisines : glisser, ou les fleches du clavier.
  import { fly } from 'svelte/transition';
  import Feuille from './Feuille.svelte';
  import FicheCorps from './FicheCorps.svelte';
  import { etat } from '../lib/etat.svelte.js';
  import { calme } from '../lib/mouvement.js';
  let { sujet } = $props();
  let sens = $state(0);
  const nom = $derived('a' in sujet && 'b' in sujet ? `${sujet.a.nom} contre ${sujet.b.nom}` : `${sujet.joueur} contre ${sujet.adverse}`), i = $derived(etat.suite.indexOf(sujet)), voisin = (s) => (i < 0 ? undefined : etat.suite[i + s]);
  function passer(s) { const v = voisin(s); if (v) { sens = s; etat.fiche = v; } }
  const touche = (e) => { const s = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (s && !e.target.closest?.('input, [role=tab], [role=radio]')) passer(s); };
</script>

<svelte:window onkeydown={touche} />
<Feuille {nom} haut={sujet} fermer={() => (etat.fiche = null)} serre place={i >= 0 && etat.suite.length > 1 ? `${i + 1} sur ${etat.suite.length}` : ''} peut={(s) => !!voisin(s)} {passer}>{#key sujet}<div in:fly={{ x: sens * 70, duration: calme || !sens ? 0 : 260 }}><FicheCorps {sujet} /></div>{/key}</Feuille>
