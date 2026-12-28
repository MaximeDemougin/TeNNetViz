<script>
  import Chiffre from '../composants/Chiffre.svelte';
  import Choix from '../composants/Choix.svelte';
  import Tableau from '../composants/Tableau.svelte';
  import { argent, etat, precis, ramener } from '../lib/etat.svelte.js';
  import { garder, lireGarde } from '../lib/garde.js';
  import { cote, dans, instant, nombre, pluriel, pourcent, quand } from '../lib/format.js';
  let circuits = $state.raw([]), vue = $state(lireGarde('en-cours') ?? 'heure');
  $effect(() => garder('en-cours', vue));
  const K = ['ATP', 'WTA', 'Doubles'], P = $derived(etat.suivi.en_cours.map((p) => ({ ...p, t: instant(p.quand), m: ramener(p.mise, p.mise), g: ramener(p.possible, p.mise), e: ramener(p.attendu, p.mise) })));
  const V = $derived(P.filter((p) => !circuits.length || circuits.includes(p.circuit))), som = (l, k) => l.reduce((a, p) => a + (p[k] ?? 0), 0);
  const total = $derived({ m: som(V, 'm'), g: som(V, 'g'), e: som(V, 'e') }), suivant = $derived(V.find((p) => p.t > etat.maintenant)), engage = $derived(som(V, 'mise'));
  const groupes = $derived(vue === 'competition' ? K.map((k) => ({ nom: k, circuit: k, liste: V.filter((p) => p.circuit === k) })) : [{ nom: 'Commencés', liste: V.filter((p) => p.commence) }, { nom: 'À venir', liste: V.filter((p) => !p.commence) }]);
  const basculer = (k) => (circuits = circuits.includes(k) ? circuits.filter((x) => x !== k) : [...circuits, k]);
  const colonnes = [{ cle: 't', nom: 'Heure', val: (p) => p.t, ecrire: (p) => (p.commence ? 'en cours' : quand(p.t, etat.maintenant)), gauche: true }, { cle: 'joueur', nom: 'Pari', val: (p) => p.joueur, ecrire: (p) => p.joueur, sous: (p) => `contre ${p.adverse}`, gauche: true, fort: true }, { cle: 'circuit', nom: 'Compétition', val: (p) => p.circuit, ecrire: (p) => p.circuit, ton: () => 'c', gauche: true, large: true }, { cle: 'tournoi', nom: 'Tournoi', val: (p) => p.tournoi, ecrire: (p) => p.tournoi, gauche: true, large: true },
    { cle: 'cote', nom: 'Cote', val: (p) => p.cote, ecrire: (p) => cote(p.cote), large: true }, { cle: 'juste', nom: 'Prédiction', val: (p) => p.juste, ecrire: (p) => cote(p.juste), large: true }, { cle: 'marge', nom: 'Marge', val: (p) => p.marge, ecrire: (p) => pourcent(p.marge), ton: () => 'b', large: true }, { cle: 'm', nom: 'Mise', val: (p) => p.m, ecrire: (p) => precis(p.m, false), ton: () => 'a', large: true }, { cle: 'g', nom: 'Gain', val: (p) => p.g, ecrire: (p) => precis(p.g), ton: () => 'v', fort: true }];
</script>

<div class="page">
  <h1>Paris en cours</h1>
  {#if !P.length}<p class="vide">Aucun pari en cours. <a href="#matchs-a-venir">Voir les matchs à venir</a></p>
  {:else}
  <section><h2 class="t">Vue d'ensemble</h2>
    <div class="quatre">
      <Chiffre icone="doc" titre="Total paris" valeur={nombre(V.length)}>{V.filter((p) => p.commence).length ? `dont ${pluriel(V.filter((p) => p.commence).length, 'commencé')}` : 'aucun commencé'}</Chiffre>
      <Chiffre teinte="ambre" icone="mise" titre="Mises totales" valeur={precis(total.m, false)}>{!etat.unites && etat.suivi.bankroll ? `${nombre((engage / etat.suivi.bankroll) * 100, 1)} % de la bankroll` : 'engagées'}</Chiffre>
      <Chiffre icone="gain" titre="Gains potentiels" valeur={precis(total.g)}>si tout gagne, <b class="r">{precis(-total.m)}</b> si tout perd</Chiffre>
      <Chiffre teinte="bleu" icone="attendu" titre="Gains attendus" valeur={precis(total.e)}>{pourcent(total.m ? (total.e / total.m) * 100 : 0)} des mises</Chiffre>
    </div></section>
  <section><h2 class="t">Par compétition</h2>
    <div class="trois">{#each K.map((k) => [k, P.filter((p) => p.circuit === k)]) as [k, l] (k)}<button type="button" class={k} aria-pressed={!circuits.length || circuits.includes(k)} disabled={!l.length} onclick={() => basculer(k)}><h3>{k}</h3><p>Paris <b>{l.length}</b></p><p>Mises <b class="a">{precis(som(l, 'm'), false)}</b></p><p>Gains potentiels <b class="v">{precis(som(l, 'g'))}</b></p><p>Attendu <b class="b">{precis(som(l, 'e'))}</b></p></button>{/each}</div></section>
  <section>
    <div class="entete"><Choix nom="Affichage" options={[['heure', 'Par heure'], ['competition', 'Par compétition'], ['liste', 'Liste']]} bind:valeur={vue} />{#if suivant}<p class="discret">Prochain : <b class="blanc">{suivant.joueur}</b>, {dans(suivant.t - etat.maintenant)}</p>{/if}</div>
    {#if vue === 'liste'}<Tableau {colonnes} lignes={V} cle={(p) => p.id + p.joueur} titre="Paris en cours" clic={(p) => (etat.fiche = p)} teinter={(p) => p.circuit} />
    {:else}{#each groupes.filter((g) => g.liste.length) as g (g.nom)}<h2 class="cp {g.circuit ?? ''}">{g.nom} <span>{g.liste.length}</span></h2>
      <div class="cartes">{#each g.liste as p (p.id + p.joueur)}<button type="button" class={p.circuit} onclick={() => (etat.fiche = p)}>
        <span class="h"><span><b class="c">{p.circuit}</b> {p.tournoi}</span>{#if p.commence}<b class="live">en cours</b>{:else}<b>{quand(p.t, etat.maintenant)}</b>{/if}</span>
        <span class="qui"><b>{p.joueur}</b> contre {p.adverse}</span>
        <span class="ch"><span>Mise<b class="a">{precis(p.m, false)}</b></span><span>Cote<b>{cote(p.cote)}</b></span><span>Préd.<b>{cote(p.juste)}</b></span><span>Marge<b class="b">{pourcent(p.marge)}</b></span></span>
        <span class="gp">Gain potentiel <b>{precis(p.g)}</b></span></button>{/each}</div>{/each}{/if}
  </section>
  {/if}
</div>

<style>
  .t { margin-bottom: 14px; } .blanc { color: var(--encre); } .trois { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; }
  .trois button { border: 1px solid color-mix(in srgb, var(--c) 45%, transparent); background: var(--carte); border-radius: 12px; padding: 12px 16px; } .trois button[aria-pressed='false'], .trois button:disabled { opacity: 0.45; } .trois h3 { color: var(--c); text-align: center; font-size: 19px; margin-bottom: 5px; } .trois p { display: flex; justify-content: space-between; color: var(--e2); line-height: 1.6; } .trois p b:not([class]) { color: #fff; }
  .cp { display: flex; align-items: center; gap: 10px; margin: 20px 0 12px; font-size: 20px; } .cp[class*='ATP']::before, .cp[class*='WTA']::before, .cp[class*='Doubles']::before { content: ''; width: 10px; height: 10px; border-radius: 50%; background: var(--c); } .cp span { font-weight: 400; color: var(--e2); }
  .cartes { display: grid; grid-template-columns: repeat(auto-fill, minmax(258px, 1fr)); gap: 14px; } .cartes button { background: linear-gradient(160deg, #1c1e25, #15161b); border: 1px solid var(--trait); border-radius: 14px; padding: 13px 15px; display: grid; } .cartes button:hover { border-color: color-mix(in srgb, var(--c) 60%, transparent); }
  .h { display: flex; justify-content: space-between; gap: 10px; color: var(--e2); font-size: 15px; white-space: nowrap; } .h > span { overflow: hidden; text-overflow: ellipsis; } .h > b { color: var(--encre); } .live { color: #fff !important; background: #c93636; border-radius: 5px; padding: 0 7px; font-size: 14px; }
  .qui { font-size: 18px; margin: 4px 0 9px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; color: var(--e2); } .qui b { color: #4fd0b4; } .ch { display: flex; justify-content: space-between; border-top: 1px solid var(--trait); padding-top: 8px; } .ch > span { color: var(--e2); font-size: 14.500px; } .ch b { display: block; font-size: 16px; } .ch b:not([class]) { color: var(--encre); }
  .gp { margin-top: 10px; border-radius: 9px; background: rgb(50 178 150 / 0.12); border: 1px solid rgb(50 178 150 / 0.18); display: flex; justify-content: space-between; align-items: center; padding: 5px 12px; color: var(--e2); } .gp b { font-size: 20px; color: #46c9ac; }
  @media (max-width: 900px) { .trois { grid-template-columns: minmax(0, 1fr); gap: 10px; } .trois button { display: grid; grid-template-columns: 1fr 1fr; gap: 0 22px; padding: 9px 14px; } .trois h3 { grid-column: 1 / -1; text-align: left; margin: 0; } }
</style>
