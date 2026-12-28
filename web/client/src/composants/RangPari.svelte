<script>
  // Un pari regle, sur une ligne.
  import { etat, precis } from '../lib/etat.svelte.js';
  import { cote, date, ton } from '../lib/format.js';
  let { o, jour = false, sujet = true } = $props();
</script>

<button type="button" class="rang {o.circuit}" onclick={() => (etat.fiche = o)}><i class="point"></i><span class="q">{sujet ? o.joueur : o.adverse}<small>{jour ? `${date(o.jour)}, ` : ''}{sujet ? `contre ${o.adverse}` : o.tournoi}</small></span><span class="k">{cote(o.cote)}</span><span class="g {ton(o.gain)}">{precis(o.gain)}</span></button>

<style> .rang { grid-template-columns: 9px minmax(0, 1fr) 56px 92px; } .k { color: var(--e2); text-align: right; } </style>
