<script>
  import Carte from '../composants/Carte.svelte';
  import Courbe from '../composants/Courbe.svelte';
  import Decoupage from '../composants/Decoupage.svelte';
  import MesParis from '../composants/MesParis.svelte';
  import Tete from '../composants/Tete.svelte';
  import { hasard, synthese, tranches } from '../lib/calculs.js';
  import { argent, etat } from '../lib/etat.svelte.js';
  import { nombre, pourcent, ton } from '../lib/format.js';
  let vise = $state.raw(null);
  const d = $derived(etat.retenus), s = $derived(synthese(d)), h = $derived(hasard(d)), B = $derived(tranches(d)), barres = (f, e) => B.map((g) => ({ v: f(g), nom: g.nom, dit: e(f(g)) })), ecart = $derived(s.gain - s.attendu);
  // Les scores bougent vite : on les relit tant que la page est a l'ecran.
  $effect(() => { const t = setInterval(() => !document.hidden && etat.enCours && etat.suivi?.en_cours.some((p) => p.commence) && etat.suivreDirect(), 15_000); return () => clearInterval(t); });
</script>

<div class="tout">
  <Tete />
  <div class="k4">
    <Carte teinte={s.gain < 0 ? 'rouge' : 'vert'} titre="Gains nets" signe valeur={argent(s.gain)} barres={barres((g) => g.gain, argent)}>ROI <b class={ton(s.roi)}>{pourcent(s.roi)}</b></Carte>
    <Carte teinte="bleu" titre="Gains attendus" valeur={argent(s.attendu)} barres={barres((g) => g.attendu, argent)}>{s.paris ? `tu es ${argent(Math.abs(ecart), false)} ${ecart < 0 ? 'en dessous' : 'au-dessus'}${h ? (h.etat === 'normal' ? ', normal' : ', rare') : ''}` : 'aucun pari'}</Carte>
    <Carte teinte="ambre" titre="Mises totales" valeur={argent(s.mise, false, 0)} barres={barres((g) => g.mise, (v) => argent(v, false, 0))}>{s.paris ? `${argent(s.mise / s.paris, false, 1)} par pari` : 'rien de misé'}</Carte>
    <Carte teinte="encre" titre="Paris" valeur={nombre(s.paris)} barres={barres((g) => g.paris, nombre)}>{s.paris ? `${pourcent(s.taux, 0, false)} gagnés` : 'aucun réglé'}</Carte>
  </div>
  <div class="bas"><div class="gauche"><Courbe paris={d} choisir={(o) => (vise = o)} periode={(p) => etat.choisirPeriode(p)} /><Decoupage /></div><MesParis bind:vise /></div>
</div>

<style>
  .bas { display: grid; grid-template-columns: minmax(0, 1fr) 400px; gap: 18px; } .gauche { display: grid; gap: 18px; align-content: start; grid-template-columns: minmax(0, 1fr); }
  @media (max-width: 1240px) { .bas { grid-template-columns: minmax(0, 1fr) 360px; } } @media (max-width: 1100px) { .bas { grid-template-columns: minmax(0, 1fr); } .gauche { display: contents; } .bas > :global(.liste) { order: 1; } .gauche > :global(.ct:nth-child(2)) { order: 2; } } @media (max-width: 900px) { .bas { gap: 10px; } }
</style>
