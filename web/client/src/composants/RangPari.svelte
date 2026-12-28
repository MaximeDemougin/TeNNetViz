<script>
  // Un pari regle, sur une ligne.
  import { survol } from '../lib/bulle.svelte.js';
  import { etat, precis } from '../lib/etat.svelte.js';
  import { cote, date, pourcent, ton } from '../lib/format.js';
  let { o, jour = false, sujet = true } = $props();
</script>

<button type="button" class="rp {o.circuit}" onclick={() => (etat.fiche = o)} {@attach survol(() => ({ classe: o.circuit, titre: o.tournoi, sous: [o.tour, o.surface, o.score].filter(Boolean).join(', '), lignes: [['Mise', precis(o.mise, false)], ['Cote', cote(o.cote)], ['Marge', pourcent(o.marge)]] }), null, null, 'gauche')}><span class="q"><b>{sujet ? o.joueur : o.adverse}</b><small>{jour ? date(o.jour) : `contre ${o.adverse}`}</small></span><span class="g {ton(o.gain)}">{precis(o.gain)}</span></button>

<style> .rp { position: relative; display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: center; gap: 12px; width: calc(100% + 24px); margin-inline: -12px; padding: 7px 12px; border-radius: 14px; transition: background 0.18s, opacity 0.25s; } .q { display: grid; white-space: nowrap; } .q > * { overflow: hidden; text-overflow: ellipsis; } b { font-weight: 500; } .g { font-weight: 600; white-space: nowrap; } @media (hover: hover) { .rp:hover { background: var(--survol); } } </style>
