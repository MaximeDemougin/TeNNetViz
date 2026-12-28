<script>
  import Carte from '../composants/Carte.svelte';
  import Courbe from '../composants/Courbe.svelte';
  import Decoupage from '../composants/Decoupage.svelte';
  import Forme from '../composants/Forme.svelte';
  import MesParis from '../composants/MesParis.svelte';
  import Repartition from '../composants/Repartition.svelte';
  import Tete from '../composants/Tete.svelte';
  import { hasard, synthese, tranches } from '../lib/calculs.js';
  import { argent, etat } from '../lib/etat.svelte.js';
  import { nombre, pourcent, ton } from '../lib/format.js';
  let vise = $state.raw(null);
  const d = $derived(etat.retenus), s = $derived(synthese(d)), h = $derived(hasard(d)), B = $derived(tranches(d)), barres = (f, e) => B.map((g) => ({ v: f(g), titre: `${g.nom} : ${e(f(g))}` }));
  // Les scores bougent vite : on les relit tant que la page est a l'ecran.
  $effect(() => { const t = setInterval(() => !document.hidden && etat.enCours && etat.suivi?.en_cours.some((p) => p.commence) && etat.suivreDirect(), 15_000); return () => clearInterval(t); });
</script>

<div class="tout">
  <Tete />
  <div class="k4">
    <Carte teinte="vert" icone="liste" titre="Total paris" valeur={nombre(s.paris)} barres={barres((g) => g.paris, (v) => `${nombre(v)} paris`)}>{s.paris ? `${nombre(s.gagnes)} ${s.gagnes > 1 ? 'gagnés' : 'gagné'}, ${pourcent(s.taux, 0, false)}` : 'aucun réglé'}</Carte>
    <Carte teinte="ambre" icone="euro" titre="Mises totales" valeur={argent(s.mise, false, 0)} barres={barres((g) => g.mise, (v) => argent(v, false, 0))}>{s.paris ? `${argent(s.mise / s.paris, false, 1)} en moyenne` : 'rien de misé'}</Carte>
    <Carte teinte={s.gain < 0 ? 'rouge' : 'vert'} icone="gain" titre="Gains nets" valeur={argent(s.gain)} barres={barres((g) => g.gain, argent)}>ROI <b class={ton(s.roi)}>{pourcent(s.roi)}</b></Carte>
    <Carte teinte="bleu" icone="attendu" titre="Gains attendus" valeur={argent(s.attendu)} barres={barres((g) => g.attendu, argent)}><span title={h ? `Le hasard seul fait bouger le résultat de ${argent(h.demi, false)} autour de l'attendu, neuf fois sur dix.` : 'Trop peu de matchs pour juger cet écart.'}>écart <b class={ton(s.gain - s.attendu)}>{argent(s.gain - s.attendu)}</b>{h ? (h.etat === 'normal' ? ', normal' : ', rare') : ''}</span></Carte>
  </div>
  <div class="bas"><div class="gauche">
      <Courbe paris={d} choisir={(o) => (vise = o)} periode={(p) => etat.choisirPeriode(p)} />
      <Decoupage />
      <div class="duo"><Forme paris={d} choisir={(o) => (vise = o)} /><Repartition paris={d} /></div>
    </div><MesParis bind:vise /></div>
</div>

<style>
  .tout { display: grid; gap: 14px; grid-template-columns: minmax(0, 1fr); } .k4 { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; } .bas { display: grid; grid-template-columns: minmax(0, 1fr) 388px; gap: 14px; } .gauche { display: grid; gap: 14px; align-content: start; grid-template-columns: minmax(0, 1fr); } .duo { display: grid; grid-template-columns: 1.35fr 1fr; gap: 14px; }
  @media (max-width: 1240px) { .bas { grid-template-columns: minmax(0, 1fr) 350px; } } @media (max-width: 1100px) { .k4 { grid-template-columns: repeat(2, minmax(0, 1fr)); } .bas { grid-template-columns: minmax(0, 1fr); } .gauche { display: contents; } .bas > :global(.liste) { order: 1; } .gauche > :global(.ct:nth-child(2)), .duo { order: 2; } }
  @media (max-width: 900px) { .tout, .k4, .bas, .duo { gap: 10px; } } @media (max-width: 600px) { .duo { grid-template-columns: minmax(0, 1fr); } }
</style>
