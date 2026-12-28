<script>
  // Les machines : ce qui cloche, les cotes OrbitX, la collecte du direct, et
  // les joueurs que la recherche trouve mal.
  import Carnet from '../composants/Carnet.svelte';
  import Carte from '../composants/Carte.svelte';
  import Feuille from '../composants/Feuille.svelte';
  import Graphe from '../composants/Graphe.svelte';
  import Icone from '../composants/Icone.svelte';
  import Onglets from '../composants/Onglets.svelte';
  import Segments from '../composants/Segments.svelte';
  import Suite from '../composants/Suite.svelte';
  import Table from '../composants/Table.svelte';
  import * as api from '../lib/api.js';
  import { sansAccents } from '../lib/calculs.js';
  import { etat } from '../lib/etat.svelte.js';
  import { cote, date, heure, instant, jourDe, nombre, pluriel, pourcent, quand } from '../lib/format.js';
  let vue = $state('alertes'), q = $state(''), erreur = $state(''), s = $state.raw(null), c = $state.raw(null), w = $state.raw(null), k = $state.raw(null);
  let quoi = $state('avant'), bons = $state(false), seules = $state(false), fond = $state(false), n = $state(12), appar = $state('tous'), vus = $state('jamais'), ouvert = $state.raw(null), detail = $state.raw(null);
  const debut = $derived(`${/^\d+$/.test(etat.saison) ? etat.saison : new Date(etat.maintenant).getUTCFullYear()}-01-01`), dire = (x) => (erreur = x.message);
  $effect(() => { etat.suivi; api.sante().then((r) => (s = r)).catch(dire); });
  $effect(() => { const d = debut; c = null; api.couverture(d).then((r) => d === debut && (c = r)).catch(dire); });
  // Les prix bougent vite, la collecte une fois par nuit : chacun son rythme, et seulement si on regarde.
  $effect(() => { if (vue !== 'cotes') return; const lire = () => !document.hidden && api.cotes().then((r) => (w = r)).catch(dire); lire(); const t = setInterval(lire, 15_000); return () => clearInterval(t); });
  $effect(() => { if (vue === 'collecte' && !k) api.collecte().then((r) => (k = r)).catch(dire); });
  $effect(() => { const m = ouvert; detail = null; if (m) api.matchCollecte(m.ids).then((r) => m === ouvert && (detail = r)).catch(dire); });
  const cherche = $derived(sansAccents(q.trim())), va = (...t) => sansAccents(t.join(' ')).includes(cherche);
  const ordre = { agir: 0, surveiller: 1, ok: 2 }, points = $derived([...etat.suivi.points].sort((a, b) => ordre[a.niveau] - ordre[b.niveau]));
  const picks = $derived((etat.suivi.a_venir ?? []).filter((m) => (m.a.ok || m.b.ok) && !m.parie).map((m) => ({ m, p: (m.a.marge ?? -99) > (m.b.marge ?? -99) ? m.a : m.b })).sort((a, b) => b.p.marge - a.p.marge).slice(0, 6));
  const M = $derived((w?.marches ?? []).filter((m) => (quoi === 'tous' || (quoi === 'avant') !== m.commence) && (!seules || m.a.ok || m.b.ok) && va(m.a.nom, m.b.nom, m.tournoi, m.marche))), avec = $derived((w?.marches ?? []).filter((m) => m.a.ok || m.b.ok).length);
  const age = $derived.by(() => { if (!w?.marches.length) return null; const t = Math.max(...w.marches.map((m) => instant(m.maj) || 0)); return Math.max(0, Math.round((instant(w.maintenant) - t) / 1000)); });
  const J = $derived(c?.joueurs ?? []), total = $derived(J.reduce((a, j) => a + j.matchs, 0)), trouves = $derived(J.reduce((a, j) => a + j.trouves, 0)), jamais = $derived(J.filter((j) => !j.trouves)), partiels = $derived(J.filter((j) => j.trouves && j.trouves < j.matchs)), V = $derived((vus === 'jamais' ? jamais : partiels).filter((j) => va(j.joueur)).sort((a, b) => b.matchs - b.trouves - (a.matchs - a.trouves)));
  const K = $derived((k?.matchs ?? []).filter((m) => (appar === 'tous' || (appar === 'oui') === m.apparie) && va(m.a, m.b, m.tournoi))), relies = $derived((k?.matchs ?? []).filter((m) => m.apparie).length), jour = (j) => date(jourDe(instant(j)));
  const mesure = (i, v) => (v.valeur === null ? 'pas de mesure' : pourcent(v.valeur * 100, 1, false)), seuil = (i) => `${i.sens === 'min' ? 'au moins' : 'au plus'} ${nombre(i.seuil * 100)} %`;
  const teinte = { conforme: 'vert', hors_seuil: 'rouge', sans_mesure: 'bleu' }, base = [{ cle: 'quand', nom: 'Heure', val: (x) => x.quand, ecrire: (x) => quand(instant(x.quand), etat.maintenant), gauche: true, ton: () => 'discret' }, { cle: 'match', nom: 'Match', val: (x) => x.match, ecrire: (x) => x.match, gauche: true, fort: true }];
  const colJours = $derived([{ cle: 'jour', nom: 'Jour', val: (x) => x.jour, ecrire: (x) => jour(x.jour), gauche: true, fort: true }, { cle: 'marches', nom: 'Marchés', val: (x) => x.marches, ecrire: (x) => (x.marches === null ? 'pas de mesure' : nombre(x.marches)), plus: true }, ...(k?.indicateurs ?? []).map((i) => ({ cle: i.cle, nom: i.nom, val: (x) => x[i.cle].valeur, ecrire: (x) => mesure(i, x[i.cle]), ton: (x) => ({ conforme: '', hors_seuil: 'r', sans_mesure: 'discret' })[x[i.cle].verdict] })), { cle: 'inversions', nom: 'Inversions', val: (x) => x.inversions, ecrire: (x) => (x.inversions === null ? 'pas de mesure' : nombre(x.inversions)), plus: true }, { cle: 'appels', nom: 'Appels', val: (x) => x.appels, ecrire: (x) => nombre(x.appels), plus: true }]);
  const colMatchs = [{ cle: 'jour', nom: 'Jour', val: (m) => m.quand ?? m.jour, ecrire: (m) => `${jour(m.jour)}${m.quand ? `, ${heure(instant(m.quand))}` : ''}`, gauche: true, ton: () => 'discret' }, { cle: 'match', nom: 'Match', val: (m) => m.a, ecrire: (m) => `${m.a} - ${m.b}`, gauche: true, fort: true }, { cle: 'tournoi', nom: 'Tournoi', val: (m) => m.tournoi, ecrire: (m) => m.tournoi, gauche: true, large: true }, { cle: 'circuit', nom: 'Circuit', val: (m) => m.circuit, ecrire: (m) => m.circuit, gauche: true, ton: () => 'discret', large: true }, { cle: 'apparie', nom: 'Marché', val: (m) => +m.apparie, ecrire: (m) => (m.apparie ? 'relié' : 'absent'), ton: (m) => (m.apparie ? 'v' : 'discret') }];
  const serie = (c) => (detail?.serie ?? []).filter((r) => r[c] > 1).map((r) => [instant(r.t), r[c]]);
</script>

<div class="tout">
  <div class="nav2"><h1>Alertes</h1></div>
  {#if erreur}<div class="ct err" role="alert">{erreur}</div>{/if}
  <div class="ct barre"><Onglets nom="Machines" options={[['alertes', 'Alertes', etat.alertes.length || undefined], ['cotes', 'Cotes OrbitX'], ['collecte', 'Collecte du direct'], ['joueurs', 'Joueurs mal trouvés', c ? jamais.length : undefined]]} valeur={vue} changer={(v) => { vue = v; q = ''; erreur = ''; }} /></div>

  {#if vue === 'alertes'}
    <div class="ct"><ul>{#each points.filter((p) => p.niveau !== 'ok' || bons) as p, i (i)}<li class={p.niveau}><span><Icone nom={p.niveau === 'ok' ? 'ok' : 'alerte'} taille={18} trait={1.8} /></span><p><b>{p.titre}</b>{#if p.detail && !(etat.unites && p.detail.includes('€'))}<small>{p.detail}</small>{/if}</p></li>{/each}
      {#if points.some((p) => p.niveau === 'ok')}<li class="ok"><span><Icone nom="ok" taille={18} trait={1.8} /></span><p><button type="button" class="doux" aria-expanded={bons} onclick={() => (bons = !bons)}>{bons ? 'Replier' : `${pluriel(points.filter((p) => p.niveau === 'ok').length, 'contrôle')} sans problème`}</button></p></li>{/if}</ul></div>
    <div class="duo2"><div class="ct"><header><h2>Pas encore réglés</h2></header>{#if s}<Table colonnes={[...base, { cle: 'heures', nom: 'Attente', val: (x) => x.heures, ecrire: (x) => `${nombre(x.heures)} h`, ton: (x) => (x.heures > 24 ? 'r' : '') }]} lignes={s.retards} cle={(x) => x.id + x.match} vide="Aucun match en retard." />{/if}</div>
      <div class="ct"><header><h2>Sans marché OrbitX</h2></header>{#if s}<Table colonnes={[...base, { cle: 'tournoi', nom: 'Tournoi', val: (x) => x.tournoi, ecrire: (x) => x.tournoi, large: true }]} lignes={s.orphelins ?? []} cle={(x) => x.id + x.match} vide={s.orphelins === null ? 'Illisible pour l’instant.' : 'Tous les matchs ont leur marché.'} />{/if}</div></div>
    <div class="ct"><header><h2>À prendre</h2><a class="pp" href="#a-venir">Tout voir</a></header><Table colonnes={[{ cle: 'quand', nom: 'Heure', val: (x) => x.m.quand, ecrire: (x) => quand(instant(x.m.quand), etat.maintenant), gauche: true, ton: () => 'discret' }, { cle: 'joueur', nom: 'Joueur', val: (x) => x.p.nom, ecrire: (x) => x.p.nom, gauche: true, fort: true }, { cle: 'tournoi', nom: 'Tournoi', val: (x) => x.m.tournoi, ecrire: (x) => x.m.tournoi, gauche: true, plus: true }, { cle: 'juste', nom: 'Prédiction', val: (x) => x.p.juste, ecrire: (x) => cote(x.p.juste), plus: true }, { cle: 'prix', nom: 'Cote', val: (x) => x.p.prix, ecrire: (x) => cote(x.p.prix), large: true }, { cle: 'marge', nom: 'Marge', val: (x) => x.p.marge, ecrire: (x) => pourcent(x.p.marge), ton: () => 'v' }]} lignes={picks} cle={(x) => x.m.id} clic={(x) => (etat.fiche = x.m)} vide="Tout ce qui valait le coup est déjà parié." /></div>

  {:else if vue === 'cotes'}
    {#if !w}<div class="ct err">Lecture des marchés…</div>{:else}
    <div class="k3"><Carte teinte="bleu" titre="Marchés suivis" valeur={nombre(w.marches.length)}>{pluriel(w.marches.filter((m) => m.commence).length, 'commencé')}</Carte><Carte teinte={avec ? 'vert' : 'encre'} titre="Occasions au lay" valeur={nombre(avec)}>plus de {nombre(w.minimum)} %</Carte><Carte teinte={age !== null && age > 300 ? 'rouge' : 'vert'} icone="horloge" titre="Dernier prix reçu" valeur={age === null ? '—' : age < 120 ? `${age} s` : `${nombre(age / 60)} min`}>relu toutes les 15 s</Carte></div>
    <div class="rangee"><Segments nom="Marchés" options={[['avant', 'Avant match'], ['pendant', 'Commencés'], ['tous', 'Tous']]} valeur={quoi} changer={(v) => { quoi = v; n = 12; }} /><button type="button" class="p" aria-pressed={seules} onclick={() => (seules = !seules)}>Occasions seulement</button><button type="button" class="p" aria-pressed={fond} onclick={() => (fond = !fond)}>Tout le carnet</button><input class="champ" type="search" placeholder="Joueur, tournoi ou marché" aria-label="Chercher un marché" bind:value={q} /></div>
    <div class="carnets">{#each M.slice(0, n) as m, i (m.marche || i)}<Carnet {m} minimum={w.minimum} {fond} />{:else}<div class="ct err">Aucun marché avec ces filtres.</div>{/each}</div><Suite reste={M.length - n} plus={() => (n += 12)} />{/if}

  {:else if vue === 'collecte'}
    {#if !k}<div class="ct err">Lecture du bilan…</div>{:else}
    {#if k.jours.length}<div class="k3">{#each k.indicateurs as i (i.cle)}<Carte teinte={teinte[k.jours[0][i.cle].verdict]} titre={i.nom} valeur={mesure(i, k.jours[0][i.cle])} barres={[...k.jours].reverse().map((x) => ({ v: x[i.cle].valeur ?? 0, nom: jour(x.jour), dit: mesure(i, x[i.cle]) }))}>{seuil(i)}</Carte>{/each}</div>{/if}
    <div class="ct"><header><h2>Jour par jour</h2></header><Table colonnes={colJours} lignes={k.jours} cle={(x) => x.jour} pas={14} vide="Aucun bilan pour l’instant : il s’écrit chaque nuit." /></div>
    <div class="ct"><header><h2>Matchs collectés</h2><p class="discret">{nombre(relies)} sur {nombre(k.matchs.length)} reliés</p><input class="champ" type="search" placeholder="Joueur ou tournoi" aria-label="Chercher un match collecté" bind:value={q} /><Segments nom="Marché" options={[['tous', 'Tous'], ['oui', 'Reliés'], ['non', 'Sans marché']]} valeur={appar} changer={(v) => (appar = v)} /></header>
      <Table colonnes={colMatchs} lignes={K} cle={(m) => m.ids} pas={20} clic={(m) => (ouvert = m)} teinter={(m) => m.circuit} vide="Aucun match avec ces filtres." /></div>{/if}

  {:else}
    {#if !c}<div class="ct err">Lecture…</div>{:else}
    <div class="k4"><Carte teinte="bleu" titre="Joueurs analysés" valeur={nombre(J.length)}>depuis janvier</Carte><Carte teinte="vert" titre="Matchs trouvés" valeur={total ? pourcent((trouves / total) * 100, 1, false) : '—'}>comptés par joueur</Carte><Carte teinte="rouge" titre="Jamais trouvés" valeur={nombre(jamais.length)}>souvent un autre nom</Carte><Carte teinte="ambre" titre="Trouvés en partie" valeur={nombre(partiels.length)}>{pluriel(c.hors_perimetre, 'match')} hors périmètre</Carte></div>
    <div class="ct"><header><Segments nom="Joueurs" options={[['jamais', 'Jamais trouvés', jamais.length], ['partiels', 'En partie', partiels.length]]} valeur={vus} changer={(v) => (vus = v)} /><span class="pousse"></span><input class="champ" type="search" placeholder="Chercher un joueur" aria-label="Chercher un joueur" bind:value={q} /></header>
      <Table colonnes={[{ cle: 'joueur', nom: 'Joueur', val: (j) => j.joueur, ecrire: (j) => j.joueur, gauche: true, fort: true }, { cle: 'circuit', nom: 'Circuit', val: (j) => j.circuit, ecrire: (j) => j.circuit, gauche: true, ton: () => 'c' }, { cle: 'matchs', nom: 'Matchs', val: (j) => j.matchs, ecrire: (j) => nombre(j.matchs) }, { cle: 'manques', nom: 'Manqués', val: (j) => j.matchs - j.trouves, ecrire: (j) => nombre(j.matchs - j.trouves), ton: () => 'r' }, { cle: 'part', nom: 'Trouvés', val: (j) => j.trouves / j.matchs, ecrire: (j) => pourcent((j.trouves / j.matchs) * 100, 0, false), large: true }]} lignes={V} cle={(j) => j.joueur + j.circuit} teinter={(j) => j.circuit} pas={25} vide="Aucun joueur ici." /></div>{/if}
  {/if}
</div>
{#if ouvert}<Feuille nom="{ouvert.a} contre {ouvert.b}" haut={ouvert.ids} fermer={() => (ouvert = null)}><h2 class="titre">{ouvert.a}<br />{ouvert.b}</h2><p class="discret">{ouvert.circuit}, {ouvert.tournoi}, {jour(ouvert.jour)}</p>
  {#if !detail}<p class="vide">Lecture…</p>{:else}<div class="boites deux"><div><small>Dernier score</small><b>{detail.score ?? '—'}</b></div><div><small>Relevés du point par point</small><b>{nombre(detail.releves)}</b></div></div>
    {#if serie('back_odds_a').length > 1}<div class="gr2"><Graphe nom="Cotes pendant le match" hauteur={220} log ecrireY={(v) => nombre(v, v < 2 ? 2 : v < 10 ? 1 : 0)} reperesY={[1.01, 1.1, 1.25, 1.5, 2, 3, 5, 10, 20, 50, 100, 300, 1000]} series={[{ nom: 'a', points: serie('back_odds_a'), couleur: '#5b9bfa', escalier: true }, { nom: 'b', points: serie('back_odds_b'), couleur: '#ec5fa5', escalier: true }]} /></div><p class="leg"><span style:--t="#5b9bfa">{ouvert.a}</span><span style:--t="#ec5fa5">{ouvert.b}</span></p>
    {:else}<p class="vide">{ouvert.apparie ? 'Les cotes de ce match ne sont plus en base : elle ne garde que deux ou trois jours. Les fichiers du collecteur les ont encore.' : 'Ce match n’a pas été relié à un marché : pas de cotes.'}</p>{/if}{/if}</Feuille>{/if}

<style>
  .err { padding: 20px 24px; color: var(--e2); } ul { padding: 12px 24px; } li { display: flex; gap: 16px; align-items: center; padding: 11px 0; } li > span { width: 40px; height: 40px; border-radius: 13px; display: grid; place-items: center; flex: none; background: rgb(46 189 150 / 0.14); color: var(--vert); transition: scale 0.35s var(--souple); } li:hover > span { scale: 1.12; } .surveiller > span { background: rgb(251 191 36 / 0.15); color: var(--ambre); } .agir > span { background: rgb(240 96 95 / 0.17); color: var(--rouge); } li b { font-size: 17px; } li small { display: block; } li button { min-height: 40px; }
  header a { text-decoration: none; } .carnets { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px; } .rangee .champ { height: 40px; border-radius: 99px; background: var(--carte); margin-left: auto; width: 240px; } .pousse { margin-left: auto; } .titre { font-size: 24px; padding-right: 40px; } .deux { margin: 20px 0; } .gr2 { margin: 0 -10px; } .leg { display: flex; gap: 18px; color: var(--e2); padding-top: 8px; } .leg span::before { content: ''; display: inline-block; width: 16px; border-top: 3px solid var(--t); vertical-align: 5px; margin-right: 8px; }
  @media (max-width: 1100px) { .carnets { grid-template-columns: minmax(0, 1fr); } .duo2 { grid-template-columns: minmax(0, 1fr); } } @media (max-width: 900px) { ul { padding: 8px 14px; } .carnets { gap: 10px; } .rangee .champ { flex: none; height: 44px; margin-left: 0; } .rangee > :global(*) { flex: none; } .pousse { display: none; } }
</style>
