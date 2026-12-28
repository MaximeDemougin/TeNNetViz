<script>
  import Bulles from '../composants/Bulles.svelte';
  import Carte from '../composants/Carte.svelte';
  import Feuille from '../composants/Feuille.svelte';
  import Fourchette from '../composants/Fourchette.svelte';
  import Graphe from '../composants/Graphe.svelte';
  import Forme from '../composants/Forme.svelte';
  import RangPari from '../composants/RangPari.svelte';
  import Table from '../composants/Table.svelte';
  import Tete from '../composants/Tete.svelte';
  import { fourchette, joueurs, sansAccents } from '../lib/calculs.js';
  import { large } from '../lib/ecran.svelte.js';
  import { argent, etat } from '../lib/etat.svelte.js';
  import { cote, date, nombre, pluriel, pourcent, ton } from '../lib/format.js';
  let q = $state(''), voulu = $state(null), tri = $state.raw(null);
  const J = $derived(joueurs(etat.retenus)), V = $derived(J.filter((j) => sansAccents(j.nom).includes(sansAccents(q.trim())))), rang = $derived([...J].sort((a, b) => a.gain - b.gain)), bas = $derived(rang[0]), haut = $derived(rang.at(-1)), positifs = $derived(J.filter((j) => j.gain > 0).length);
  const j = $derived(J.find((x) => x.nom === voulu) ?? (large.current ? V[0] : null)), f = $derived(j ? fourchette(j.liste) : null), cumul = $derived.by(() => { let c = 0; return j ? [[0, 0], ...j.liste.map((o, i) => [i + 1, (c += o.gain)])] : []; });
  const colonnes = [{ cle: 'nom', nom: 'Joueur', val: (x) => x.nom, dessin: true, gauche: true }, { cle: 'forme', nom: 'Derniers paris', dessin: true, gauche: true, large: true }, { cle: 'taux', nom: 'Gagnés', val: (x) => x.taux, ecrire: (x) => pourcent(x.taux, 0, false), plus: true }, { cle: 'cote', nom: 'Cote moyenne', val: (x) => x.cote, ecrire: (x) => cote(x.cote), plus: true }, { cle: 'mise', nom: 'Mises', val: (x) => x.mise, ecrire: (x) => argent(x.mise, false, 0), plus: true }, { cle: 'attendu', nom: 'Attendu', val: (x) => x.attendu, ecrire: (x) => argent(x.attendu), plus: true }, { cle: 'roi', nom: 'ROI', val: (x) => x.roi, ecrire: (x) => pourcent(x.roi), plus: true }, { cle: 'paris', nom: 'Paris', val: (x) => x.paris, ecrire: (x) => nombre(x.paris), ton: () => 'discret' }, { cle: 'gain', nom: 'Gains', val: (x) => x.gain, ecrire: (x) => argent(x.gain), ton: (x) => ton(x.gain), fort: true }];
</script>

{#snippet dessin(k, x)}{#if k === 'nom'}<b class="nom">{x.nom}</b>{:else}<Forme paris={x.liste} />{/if}{/snippet}
{#snippet fiche()}<div class="corps {j.circuit}"><p class="ou"><i></i>{j.nom}<small>{j.circuit}, {pluriel(j.gagnes, 'gagné')} sur {j.paris}</small></p>
  <p class="res {ton(j.gain)}"><b>{argent(j.gain)}</b><span>pour {argent(j.attendu)} attendus</span></p>
  {#if j.paris > 2}<div class="gr"><Graphe nom="Gains cumulés sur ce joueur" hauteur={160} ecrireY={(v) => argent(v, false, 0)} series={[{ nom: 'gains', points: cumul, couleur: j.gain < 0 ? '#f0605f' : '#2ebd96', aire: true }]} lire={(x) => { const k = Math.round(x); return { x: k, texte: k ? `${date(j.liste[k - 1].jour)} : ${argent(cumul[k][1])}` : 'départ' }; }} /></div>{/if}
  {#if f.bas === null}<p class="note">Trop peu de matchs pour savoir si c’est de la chance.</p>{:else}<p class="note fo">Neuf fois sur dix, entre {pourcent(f.bas, 0)} et {pourcent(f.haut, 0)} <Fourchette roi={j.roi} bas={f.bas} haut={f.haut} attendu={j.roiAttendu} verdict={f.verdict} /></p>{/if}
  <div class="paris">{#each [...j.liste].reverse() as o (o.rang)}<RangPari {o} jour sujet={false} />{/each}</div></div>{/snippet}

<div class="tout">
  <Tete titre="Joueurs" />
  {#if !J.length}<div class="ct vide2">Aucun pari avec ces filtres.</div>
  {:else}
  <div class="k4"><Carte teinte="bleu" titre="Joueurs" valeur={nombre(J.length)}>{nombre(J.filter((x) => x.paris === 1).length)} avec un seul pari</Carte><Carte teinte="vert" titre="Dans le vert" valeur={nombre(positifs)}>{nombre((positifs / J.length) * 100)} % des joueurs</Carte><Carte teinte={haut.gain > 0 ? 'vert' : 'encre'} titre="Plus gros gain" valeur={haut.gain > 0 ? argent(haut.gain) : 'Aucun'}>{haut.gain > 0 ? `${haut.nom}, ${pluriel(haut.paris, 'pari')}` : 'personne dans le vert'}</Carte><Carte teinte={bas.gain < 0 ? 'rouge' : 'encre'} titre="Plus grosse perte" valeur={bas.gain < 0 ? argent(bas.gain) : 'Aucune'}>{bas.gain < 0 ? `${bas.nom}, ${pluriel(bas.paris, 'pari')}` : 'personne dans le rouge'}</Carte></div>
  <div class="avec"><div>
      <div class="ct"><header><h2>ROI selon le nombre de paris</h2><p class="discret">entre les tirets, le hasard suffit</p></header><Bulles joueurs={J} paris={etat.retenus} choisi={j?.nom} choisir={(x) => (voulu = x.nom)} /></div>
      <div class="ct"><header><h2>Tous les joueurs</h2><input class="champ" type="search" placeholder="Chercher" aria-label="Chercher un joueur" bind:value={q} /></header>
        <Table {colonnes} lignes={V} cle={(x) => x.nom} {dessin} bind:tri nom="joueurs" titre="Joueurs" clic={(x) => (voulu = x.nom)} choisi={(x) => large.current && x === j} teinter={(x) => x.circuit} pas={20} vide="Aucun joueur de ce nom." /></div>
    </div>{#if large.current && j}<aside class="ct panneau" aria-label="Le joueur choisi">{@render fiche()}</aside>{/if}</div>
  {/if}
</div>
{#if !large.current && j}<Feuille nom={j.nom} haut={j.nom} fermer={() => (voulu = null)} serre>{@render fiche()}</Feuille>{/if}

<style>
  .vide2 { padding: 24px; color: var(--e2); } .nom { font-size: 17px; font-weight: 550; } .corps { display: grid; gap: 18px; padding: 24px; } .ou { font-weight: 600; font-size: 19px; line-height: 1.45; } .ou i { display: inline-block; width: 9px; height: 9px; border-radius: 50%; background: var(--c); margin-right: 10px; vertical-align: 2px; } .ou small { display: block; font-weight: 450; padding-left: 19px; } .res { display: flex; align-items: baseline; flex-wrap: wrap; gap: 0 11px; } .res b { font-size: 40px; font-weight: 800; letter-spacing: -0.03em; line-height: 1.1; } .res span { color: var(--e2); } .note { color: var(--e2); } .fo { display: flex; align-items: center; justify-content: space-between; gap: 10px; } .gr { margin: 0 -10px 0 -14px; }
</style>
