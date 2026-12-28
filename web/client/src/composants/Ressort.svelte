<script>
  // Les groupes dont le ROI sort de ce que le hasard permet -- et combien le
  // hasard seul en ferait sortir : sans ce chiffre, une liste de trouvailles ment.
  import Fourchette from './Fourchette.svelte';
  import Note from './Note.svelte';
  import Table from './Table.svelte';
  import { trouvailles } from '../lib/calculs.js';
  import { argent } from '../lib/etat.svelte.js';
  import { nombre, pluriel, pourcent, ton } from '../lib/format.js';
  let { paris, garder } = $props();
  const T = $derived(trouvailles(paris));
  const colonnes = [{ cle: 'nom', nom: 'Groupe', val: (g) => g.nom, ecrire: (g) => g.nom, gauche: true, fort: true }, { cle: 'dimension', nom: 'Vu par', val: (g) => g.dimension, ecrire: (g) => (g.dimension === 'Type de tournoi' ? 'tournoi' : g.dimension.toLowerCase()), gauche: true, ton: () => 'discret', classe: 'large' }, { cle: 'paris', nom: 'Paris', val: (g) => g.paris, ecrire: (g) => nombre(g.paris) }, { cle: 'gain', nom: 'Gains', val: (g) => g.gain, ecrire: (g) => argent(g.gain), ton: (g) => ton(g.gain), classe: 'large' }, { cle: 'attendu', nom: 'ROI attendu', val: (g) => g.roiAttendu, ecrire: (g) => pourcent(g.roiAttendu), ton: () => 'b', classe: 'large' }, { cle: 'f', nom: 'Neuf fois sur dix', dessin: true, classe: 'large' }, { cle: 'roi', nom: 'ROI', val: (g) => g.roi, dessin: true }];
</script>

{#snippet dessin(k, g)}{#if k === 'f'}<Fourchette roi={g.roi} bas={g.bas} haut={g.haut} attendu={g.roiAttendu} verdict={g.verdict} />{:else}<Note v={g.roi} />{/if}{/snippet}

{#if !T.juges}<p class="note">Il faut au moins 30 matchs dans un groupe pour en dire quelque chose.</p>
{:else}<p class="note"><b>{pluriel(T.sorties.length, 'groupe')}</b> sur {T.juges} {T.sorties.length > 1 ? 'sortent' : 'sort'} de ce que le hasard permet. À lui seul, il en ferait sortir environ {nombre(T.attendues)} : attends que ça se confirme avant de changer quoi que ce soit.</p>
  <Table {colonnes} lignes={T.sorties} cle={(g) => g.dimension + g.nom} {dessin} titre="Ce qui sort du hasard" clic={(g) => garder([[g.dimension, g.nom]])} vide="Rien ne sort du hasard." />{/if}

<style> .note { color: var(--e2); padding: 14px 18px; max-width: 90ch; } .note b { color: var(--encre); } </style>
