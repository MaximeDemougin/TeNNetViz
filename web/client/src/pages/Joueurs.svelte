<script>
  import Bulles from '../composants/Bulles.svelte';
  import Carte from '../composants/Carte.svelte';
  import Feuille from '../composants/Feuille.svelte';
  import Fourchette from '../composants/Fourchette.svelte';
  import Graphe from '../composants/Graphe.svelte';
  import Note from '../composants/Note.svelte';
  import RangPari from '../composants/RangPari.svelte';
  import Table from '../composants/Table.svelte';
  import Tete from '../composants/Tete.svelte';
  import { MATCHS_MIN, fourchette, joueurs, sansAccents } from '../lib/calculs.js';
  import { large } from '../lib/ecran.svelte.js';
  import { argent, etat } from '../lib/etat.svelte.js';
  import { cote, date, jourDe, nombre, pluriel, pourcent, ton } from '../lib/format.js';
  let q = $state(''), voulu = $state(null), tri = $state.raw(null);
  const J = $derived(joueurs(etat.retenus)), V = $derived(J.filter((j) => sansAccents(j.nom).includes(sansAccents(q.trim())))), rang = $derived([...J].sort((a, b) => a.gain - b.gain)), bas = $derived(rang[0]), haut = $derived(rang.at(-1)), positifs = $derived(J.filter((j) => j.gain > 0).length);
  const j = $derived(J.find((x) => x.nom === voulu) ?? (large.current ? V[0] : null)), f = $derived(j ? fourchette(j.liste) : null), cumul = $derived.by(() => { let c = 0; return j ? [[0, 0], ...j.liste.map((o, i) => [i + 1, (c += o.gain)])] : []; });
  const colonnes = [{ cle: 'nom', nom: 'Joueur', val: (x) => x.nom, dessin: true, gauche: true }, { cle: 'paris', nom: 'Paris', val: (x) => x.paris, ecrire: (x) => nombre(x.paris) }, { cle: 'taux', nom: 'Gagnés', val: (x) => x.taux, ecrire: (x) => pourcent(x.taux, 0, false), classe: 'large' }, { cle: 'cote', nom: 'Cote moy.', val: (x) => x.cote, ecrire: (x) => cote(x.cote), classe: 'moyen' }, { cle: 'mise', nom: 'Mises', val: (x) => x.mise, ecrire: (x) => argent(x.mise, false, 0), ton: () => 'a', classe: 'large' }, { cle: 'attendu', nom: 'Attendu', val: (x) => x.attendu, ecrire: (x) => argent(x.attendu), ton: () => 'b', classe: 'large' }, { cle: 'gain', nom: 'Gains', val: (x) => x.gain, ecrire: (x) => argent(x.gain), ton: (x) => ton(x.gain) }, { cle: 'roi', nom: 'ROI', val: (x) => x.roi, dessin: true, classe: 'large' }, { cle: 'dernier', nom: 'Dernier', val: (x) => x.dernier, ecrire: (x) => date(jourDe(x.dernier)), classe: 'moyen', ton: () => 'discret' }];
</script>

{#snippet dessin(k, x)}{#if k === 'nom'}<span class="nom">{x.nom}</span>{:else}<Note v={x.roi} peu={x.paris < MATCHS_MIN} />{/if}{/snippet}
{#snippet fiche()}<div class="corps {j.circuit}"><div class="tt"><h2>{j.nom}</h2><b class="c">{j.circuit}</b></div>
  <p class="res {j.gain < 0 ? 'mal' : 'bon'}"><span>{pluriel(j.gagnes, 'gagné')} sur {j.paris}</span><b>{argent(j.gain)}</b></p>
  <div class="boites tab"><div><small>Mises</small><b class="a">{argent(j.mise, false, 0)}</b></div><div><small>Attendu</small><b class="b">{argent(j.attendu)}</b></div><div><small>ROI</small><b>{pourcent(j.roi, 0)}</b></div><div><small>Cote moy.</small><b>{cote(j.cote)}</b></div></div>
  {#if j.paris > 2}<div class="gr"><Graphe nom="Gains cumulés sur ce joueur" hauteur={150} ecrireY={(v) => argent(v, false, 0)} series={[{ nom: 'gains', points: cumul, couleur: j.gain < 0 ? '#f0605f' : '#2ebd96', aire: true }]} lire={(x) => { const k = Math.round(x); return { x: k, texte: k ? `${date(j.liste[k - 1].jour)} : ${argent(cumul[k][1])}` : 'départ' }; }} /></div>{/if}
  {#if f.bas === null}<p class="note">Trop peu de matchs pour savoir si c’est de la chance.</p>{:else}<p class="note fo">Neuf fois sur dix, entre {pourcent(f.bas, 0)} et {pourcent(f.haut, 0)} <Fourchette roi={j.roi} bas={f.bas} haut={f.haut} attendu={j.roiAttendu} verdict={f.verdict} /></p>{/if}
  <div class="paris">{#each [...j.liste].reverse() as o (o.rang)}<RangPari {o} jour sujet={false} />{/each}</div></div>{/snippet}

<div class="tout">
  <Tete titre="Joueurs" />
  {#if !J.length}<div class="ct vide2">Aucun pari avec ces filtres.</div>
  {:else}
  <div class="k4"><Carte teinte="bleu" icone="joueur" titre="Joueurs" valeur={nombre(J.length)}>{nombre(J.filter((x) => x.paris === 1).length)} avec un seul pari</Carte><Carte teinte="vert" icone="attendu" titre="Dans le vert" valeur={nombre(positifs)}>{nombre((positifs / J.length) * 100)} % des joueurs</Carte><Carte teinte="vert" icone="gain" titre="Plus gros gain" valeur={haut.gain > 0 ? argent(haut.gain) : 'Aucun'}>{haut.gain > 0 ? `${haut.nom}, ${pluriel(haut.paris, 'pari')}` : 'personne dans le vert'}</Carte><Carte teinte="rouge" icone="baisse" titre="Plus grosse perte" valeur={bas.gain < 0 ? argent(bas.gain) : 'Aucune'}>{bas.gain < 0 ? `${bas.nom}, ${pluriel(bas.paris, 'pari')}` : 'personne dans le rouge'}</Carte></div>
  <div class="avec"><div>
      <div class="ct"><header><h2>ROI selon le nombre de paris</h2><p class="discret">entre les tirets, le hasard suffit</p></header><Bulles joueurs={J} paris={etat.retenus} choisi={j?.nom} choisir={(x) => (voulu = x.nom)} /></div>
      <div class="ct"><header><h2>Tous les joueurs</h2><input class="champ" type="search" placeholder="Chercher un joueur" aria-label="Chercher un joueur" bind:value={q} /></header>
        <Table {colonnes} lignes={V} cle={(x) => x.nom} {dessin} bind:tri titre="Joueurs" clic={(x) => (voulu = x.nom)} choisi={(x) => large.current && x === j} teinter={(x) => x.circuit} pas={30} vide="Aucun joueur de ce nom." /></div>
    </div>{#if large.current && j}<aside class="ct panneau" aria-label="Le joueur choisi">{@render fiche()}</aside>{/if}</div>
  {/if}
</div>
{#if !large.current && j}<Feuille nom={j.nom} haut={j.nom} fermer={() => (voulu = null)} serre>{@render fiche()}</Feuille>{/if}

<style>
  .vide2 { padding: 18px; color: var(--e2); } .nom { display: flex; align-items: center; gap: 10px; font-weight: 700; } .nom::before { content: ''; width: 4px; height: 20px; border-radius: 3px; background: var(--c); flex: none; } .corps { display: grid; gap: 11px; padding: 16px 18px; } .tt { display: flex; align-items: baseline; gap: 10px; } h2 { font-size: 19px; } .res { display: flex; align-items: center; justify-content: space-between; border-radius: 12px; padding: 10px 14px; font-weight: 600; } .res b { font-size: 23px; font-weight: 800; } .bon { background: rgb(46 189 150 / 0.14); } .bon b { color: var(--vert); } .mal { background: rgb(240 96 95 / 0.13); } .mal b { color: var(--rouge); } .note { color: var(--e2); font-size: 14px; } .fo { display: flex; align-items: center; justify-content: space-between; gap: 10px; } .gr { margin: 0 -8px 0 -12px; } .paris :global(.rang) { min-height: 52px; }
</style>
