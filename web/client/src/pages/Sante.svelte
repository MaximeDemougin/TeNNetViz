<script>
  // Les machines : ce qui cloche, les cotes OrbitX, et
  // les joueurs que la recherche trouve mal.
  import Emo from '../composants/Emo.svelte';
  import Carnet from '../composants/Carnet.svelte';
  import Faits from '../composants/Faits.svelte';
  import Icone from '../composants/Icone.svelte';
  import Onglets from '../composants/Onglets.svelte';
  import Segments from '../composants/Segments.svelte';
  import Suite from '../composants/Suite.svelte';
  import Table from '../composants/Table.svelte';
  import * as api from '../lib/api.js';
  import { sansAccents } from '../lib/calculs.js';
  import { etat } from '../lib/etat.svelte.js';
  import { cote, instant, nombre, pluriel, pourcent, quand } from '../lib/format.js';
  let vue = $state('alertes'), q = $state(''), erreur = $state(''), s = $state.raw(null), c = $state.raw(null), w = $state.raw(null);
  let quoi = $state('avant'), bons = $state(false), seules = $state(false), fond = $state(false), n = $state(12), vus = $state('jamais');
  const debut = $derived(`${/^\d+$/.test(etat.saison) ? etat.saison : new Date(etat.maintenant).getUTCFullYear()}-01-01`), dire = (x) => (erreur = x.message);
  $effect(() => { etat.suivi; api.sante().then((r) => (s = r)).catch(dire); });
  $effect(() => { const d = debut; c = null; api.couverture(d).then((r) => d === debut && (c = r)).catch(dire); });
  // Les prix bougent vite, on ne les relit que si on regarde.
  $effect(() => { if (vue !== 'cotes') return; const lire = () => !document.hidden && api.cotes().then((r) => (w = r)).catch(dire); lire(); const t = setInterval(lire, 15_000); return () => clearInterval(t); });
  const cherche = $derived(sansAccents(q.trim())), va = (...t) => sansAccents(t.join(' ')).includes(cherche);
  const ordre = { agir: 0, surveiller: 1, ok: 2 }, points = $derived([...etat.suivi.points].sort((a, b) => ordre[a.niveau] - ordre[b.niveau]));
  const picks = $derived((etat.suivi.a_venir ?? []).filter((m) => (m.a.ok || m.b.ok) && !m.parie).map((m) => ({ m, p: (m.a.marge ?? -99) > (m.b.marge ?? -99) ? m.a : m.b })).sort((a, b) => b.p.marge - a.p.marge).slice(0, 6));
  const M = $derived((w?.marches ?? []).filter((m) => (quoi === 'tous' || (quoi === 'avant') !== m.commence) && (!seules || m.a.ok || m.b.ok) && va(m.a.nom, m.b.nom, m.tournoi, m.marche))), avec = $derived((w?.marches ?? []).filter((m) => m.a.ok || m.b.ok).length);
  const age = $derived.by(() => { if (!w?.marches.length) return null; const t = Math.max(...w.marches.map((m) => instant(m.maj) || 0)); return Math.max(0, Math.round((instant(w.maintenant) - t) / 1000)); });
  const J = $derived(c?.joueurs ?? []), total = $derived(J.reduce((a, j) => a + j.matchs, 0)), trouves = $derived(J.reduce((a, j) => a + j.trouves, 0)), jamais = $derived(J.filter((j) => !j.trouves)), partiels = $derived(J.filter((j) => j.trouves && j.trouves < j.matchs)), V = $derived((vus === 'jamais' ? jamais : partiels).filter((j) => va(j.joueur)).sort((a, b) => b.matchs - b.trouves - (a.matchs - a.trouves)));
  const base = [{ cle: 'quand', nom: 'Heure', val: (x) => x.quand, ecrire: (x) => quand(instant(x.quand), etat.maintenant), gauche: true, ton: () => 'discret' }, { cle: 'match', nom: 'Match', val: (x) => x.match, ecrire: (x) => x.match, gauche: true, fort: true }];
</script>

<div class="tout">
  <div class="nav2"><h1>Alertes</h1></div>
  {#if erreur}<div class="ct err" role="alert">{erreur}</div>{/if}
  <div class="ct barre"><Onglets nom="Machines" options={[['alertes', 'Alertes', etat.alertes.length || undefined], ['cotes', 'Cotes OrbitX'], ['joueurs', 'Joueurs mal trouvés', c ? jamais.length : undefined]]} valeur={vue} changer={(v) => { vue = v; q = ''; erreur = ''; }} /></div>

  {#if vue === 'alertes'}
    <div class="ct"><ul>{#each points.filter((p) => p.niveau !== 'ok' || bons) as p, i (i)}<li class={p.niveau}><span><Icone nom={p.niveau === 'ok' ? 'ok' : 'alerte'} taille={18} trait={1.8} /></span><p><b>{p.titre}</b>{#if p.detail && !(etat.unites && p.detail.includes('€'))}<small>{p.detail}</small>{/if}</p></li>{/each}
      {#if points.some((p) => p.niveau === 'ok')}<li class="ok"><span><Icone nom="ok" taille={18} trait={1.8} /></span><p><button type="button" class="doux" aria-expanded={bons} onclick={() => (bons = !bons)}>{bons ? 'Replier' : `${pluriel(points.filter((p) => p.niveau === 'ok').length, 'contrôle')} sans problème`}</button></p></li>{/if}</ul></div>
    <div class="duo2"><div class="ct"><header><h2><Emo de="Pas encore réglés" />Pas encore réglés</h2></header>{#if s}<Table colonnes={[...base, { cle: 'heures', nom: 'Attente', val: (x) => x.heures, ecrire: (x) => `${nombre(x.heures)} h`, ton: (x) => (x.heures > 24 ? 'r' : '') }]} lignes={s.retards} cle={(x) => x.id + x.match} vide="Aucun match en retard." />{/if}</div>
      <div class="ct"><header><h2><Emo de="Sans marché OrbitX" />Sans marché OrbitX</h2></header>{#if s}<Table colonnes={[...base, { cle: 'tournoi', nom: 'Tournoi', val: (x) => x.tournoi, ecrire: (x) => x.tournoi, large: true }]} lignes={s.orphelins ?? []} cle={(x) => x.id + x.match} vide={s.orphelins === null ? 'Illisible pour l’instant.' : 'Tous les matchs ont leur marché.'} />{/if}</div></div>
    <div class="ct"><header><h2><Emo de="À prendre" />À prendre</h2><a class="pp" href="#a-venir">Tout voir</a></header><Table colonnes={[{ cle: 'quand', nom: 'Heure', val: (x) => x.m.quand, ecrire: (x) => quand(instant(x.m.quand), etat.maintenant), gauche: true, ton: () => 'discret' }, { cle: 'joueur', nom: 'Joueur', val: (x) => x.p.nom, ecrire: (x) => x.p.nom, gauche: true, fort: true }, { cle: 'tournoi', nom: 'Tournoi', val: (x) => x.m.tournoi, ecrire: (x) => x.m.tournoi, gauche: true, plus: true }, { cle: 'juste', nom: 'Prédiction', val: (x) => x.p.juste, ecrire: (x) => cote(x.p.juste), plus: true }, { cle: 'prix', nom: 'Cote', val: (x) => x.p.prix, ecrire: (x) => cote(x.p.prix), large: true }, { cle: 'marge', nom: 'Marge', val: (x) => x.p.marge, ecrire: (x) => pourcent(x.p.marge), ton: () => 'v' }]} lignes={picks} cle={(x) => x.m.id} clic={(x) => etat.ouvrir(x.m, picks.map((y) => y.m))} vide="Tout ce qui valait le coup est déjà parié." /></div>

  {:else if vue === 'cotes'}
    {#if !w}<div class="ct err">Lecture des marchés…</div>{:else}
    {#if age !== null && age > 300}<Faits faits={[{ nom: 'Dernier prix reçu il y a', v: `${nombre(age / 60)} min`, ton: 'r' }]} />{/if}
    <div class="rangee"><Segments nom="Marchés" options={[['avant', 'Avant match', w.marches.filter((m) => !m.commence).length], ['pendant', 'Commencés', w.marches.filter((m) => m.commence).length], ['tous', 'Tous']]} valeur={quoi} changer={(v) => { quoi = v; n = 12; }} /><button type="button" class="p" aria-pressed={seules} onclick={() => (seules = !seules)}>Occasions<small>{avec}</small></button><button type="button" class="p" aria-pressed={fond} onclick={() => (fond = !fond)}>Carnet entier</button><input class="champ" type="search" placeholder="Chercher" aria-label="Chercher un marché" bind:value={q} /></div>
    <div class="carnets">{#each M.slice(0, n) as m, i (m.marche || i)}<Carnet {m} minimum={w.minimum} {fond} />{:else}<div class="ct err">Aucun marché avec ces filtres.</div>{/each}</div><Suite reste={M.length - n} plus={() => (n += 12)} />{/if}

  {:else}
    {#if !c}<div class="ct err">Lecture…</div>{:else}
    <Faits faits={[{ nom: 'Matchs trouvés', v: total ? pourcent((trouves / total) * 100, 1, false) : '—', dit: { titre: `${nombre(J.length)} joueurs, depuis janvier`, lignes: [['Hors périmètre', nombre(c.hors_perimetre)]] } }]} />
    <div class="ct"><header><Segments nom="Joueurs" options={[['jamais', 'Jamais trouvés', jamais.length], ['partiels', 'En partie', partiels.length]]} valeur={vus} changer={(v) => (vus = v)} /><span class="pousse"></span><input class="champ" type="search" placeholder="Chercher un joueur" aria-label="Chercher un joueur" bind:value={q} /></header>
      <Table colonnes={[{ cle: 'joueur', nom: 'Joueur', val: (j) => j.joueur, ecrire: (j) => j.joueur, gauche: true, fort: true }, { cle: 'circuit', nom: 'Circuit', val: (j) => j.circuit, ecrire: (j) => j.circuit, gauche: true, ton: () => 'c' }, { cle: 'matchs', nom: 'Matchs', val: (j) => j.matchs, ecrire: (j) => nombre(j.matchs) }, { cle: 'manques', nom: 'Manqués', val: (j) => j.matchs - j.trouves, ecrire: (j) => nombre(j.matchs - j.trouves), ton: () => 'r' }, { cle: 'part', nom: 'Trouvés', val: (j) => j.trouves / j.matchs, ecrire: (j) => pourcent((j.trouves / j.matchs) * 100, 0, false), large: true }]} lignes={V} cle={(j) => j.joueur + j.circuit} teinter={(j) => j.circuit} pas={25} vide="Aucun joueur ici." /></div>{/if}
  {/if}
</div>

<style>
  .err { padding: 20px var(--bord); color: var(--e2); } ul { padding: 12px var(--bord); } li { display: flex; gap: 16px; align-items: center; padding: 11px 0; } li > span { width: 40px; height: 40px; border-radius: 14px; display: grid; place-items: center; flex: none; background: color-mix(in srgb, var(--vert) 15%, transparent); color: var(--vert); transition: scale 0.35s var(--souple); } li:hover > span { scale: 1.12; } .surveiller > span { background: color-mix(in srgb, var(--ambre) 15%, transparent); color: var(--ambre); } .agir > span { background: color-mix(in srgb, var(--rouge) 15%, transparent); color: var(--rouge); } li b { font-size: 17px; } li small { display: block; } li button { min-height: 40px; }
  header a { text-decoration: none; } .carnets { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px; } .rangee .champ { height: 40px; border-radius: 99px; background: var(--carte); margin-left: auto; flex: 0 1 240px; min-width: 0; } @media (max-width: 1240px) { .rangee .champ { flex-basis: 130px; } }  .pousse { margin-left: auto; } @media (max-width: 1100px) { .carnets { grid-template-columns: minmax(0, 1fr); } .duo2 { grid-template-columns: minmax(0, 1fr); } } @media (max-width: 900px) { ul { padding: 8px 14px; } .carnets { gap: 10px; } .rangee .champ { flex: none; height: 44px; margin-left: 0; } .rangee > :global(*) { flex: none; } .pousse { display: none; } }
</style>
