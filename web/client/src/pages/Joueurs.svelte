<script>
  import Fourchette from '../composants/Fourchette.svelte';
  import Tableau from '../composants/Tableau.svelte';
  import { fourchette, joueurs, sansAccents } from '../lib/calculs.js';
  import { argent, etat, precis } from '../lib/etat.svelte.js';
  import { cote, date, jourDe, nombre, pluriel, pourcent, ton } from '../lib/format.js';
  let q = $state(''), tri = $state.raw(null), nom = $state('');
  const J = $derived(joueurs(etat.retenus)), V = $derived(J.filter((j) => sansAccents(j.nom).includes(sansAccents(q.trim())))), j = $derived(J.find((x) => x.nom === nom) ?? null), f = $derived(j && fourchette(j.liste));
  const seuls = $derived(J.filter((x) => x.paris === 1).length);
  const colonnes = [{ cle: 'nom', nom: 'Joueur', val: (x) => x.nom, ecrire: (x) => x.nom, gauche: true, fort: true }, { cle: 'circuit', nom: 'Compétition', val: (x) => x.circuit, ecrire: (x) => x.circuit, ton: () => 'c', gauche: true, large: true }, { cle: 'paris', nom: 'Paris', val: (x) => x.paris, ecrire: (x) => nombre(x.paris) }, { cle: 'taux', nom: 'Gagnés', val: (x) => x.taux, ecrire: (x) => `${nombre(x.taux)} %`, large: true }, { cle: 'cote', nom: 'Cote moyenne', val: (x) => x.cote, ecrire: (x) => cote(x.cote), large: true }, { cle: 'mise', nom: 'Mises', val: (x) => x.mise, ecrire: (x) => argent(x.mise, false, 0), ton: () => 'a', large: true }, { cle: 'attendu', nom: 'Attendu', val: (x) => x.attendu, ecrire: (x) => argent(x.attendu), ton: () => 'b', large: true }, { cle: 'gain', nom: 'Gains', val: (x) => x.gain, ecrire: (x) => argent(x.gain), ton: (x) => ton(x.gain), fort: true }, { cle: 'dernier', nom: 'Dernier', val: (x) => x.dernier, ecrire: (x) => date(jourDe(x.dernier)), large: true }];
</script>

<div class="page">
  <h1>Joueurs</h1>
  <section class={{ avec: j }}>
    <div><div class="ligne barre"><input class="champ" type="search" placeholder="Chercher un joueur" aria-label="Chercher un joueur" bind:value={q} /><p class="discret">{pluriel(J.length, 'joueur')}, dont {nombre(seuls)} avec un seul pari</p></div>
      <Tableau {colonnes} lignes={V} cle={(x) => x.nom} bind:tri titre="Joueurs sur lesquels on a parié" clic={(x) => (nom = nom === x.nom ? '' : x.nom)} choisi={(x) => x.nom === nom} teinter={(x) => x.circuit} pas={40} vide="Aucun joueur de ce nom." /></div>
    {#if j}<aside class="boite {j.circuit}"><div class="entete"><h2>{j.nom}</h2><button type="button" class="bt" onclick={() => (nom = '')}>Fermer</button></div>
      <p class="discret">{pluriel(j.paris, 'pari')}, {pluriel(j.gagnes, 'gagné')}, <b class={ton(j.gain)}>{argent(j.gain)}</b> pour {argent(j.attendu)} attendus</p>
      {#if f.bas !== null}<p class="fo"><Fourchette roi={j.roi} bas={f.bas} haut={f.haut} attendu={j.roiAttendu} verdict={f.verdict} /> ROI {pourcent(j.roi)}</p>{:else}<p class="discret">Trop peu de matchs pour juger le ROI.</p>{/if}
      <ul>{#each [...j.liste].reverse() as o (o.rang)}<li><button type="button" onclick={() => (etat.fiche = o)}><span>{date(o.jour)}</span><span>{o.adverse}</span><span>{cote(o.cote)}</span><b class={ton(o.gain)}>{precis(o.gain)}</b></button></li>{/each}</ul></aside>{/if}
  </section>
</div>

<style>
  section { display: grid; grid-template-columns: minmax(0, 1fr); gap: 24px; align-items: start; } .avec { grid-template-columns: minmax(0, 1.9fr) minmax(0, 1fr); } .barre { margin-bottom: 14px; } .champ { width: 250px; } aside { position: sticky; top: 20px; max-height: calc(100dvh - 40px); overflow-y: auto; } .fo { display: flex; align-items: center; gap: 12px; margin-top: 6px; color: var(--e2); } ul { margin-top: 12px; }
  li button { display: grid; grid-template-columns: 60px minmax(0, 1fr) 42px 76px; gap: 10px; align-items: center; width: calc(100% + 16px); margin: 0 -8px; padding: 0 8px; min-height: 36px; border-radius: 8px; } li button:hover { background: var(--leve); } li span { color: var(--e2); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; } li b { text-align: right; }
  @media (max-width: 1100px) { .avec { grid-template-columns: minmax(0, 1fr); } aside { position: static; order: -1; max-height: none; } .champ { width: 100%; } }
</style>
