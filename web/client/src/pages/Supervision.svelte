<script>
  // Les trois comptes et les trois serveurs d'un coup d'oeil. Pour un seul compte :
  // aux autres, ni le menu ni le serveur n'en parlent.
  import Emo from '../composants/Emo.svelte';
  import Feuille from '../composants/Feuille.svelte';
  import Icone from '../composants/Icone.svelte';
  import Journal from '../composants/Journal.svelte';
  import Onglets from '../composants/Onglets.svelte';
  import Table from '../composants/Table.svelte';
  import Ordres from '../composants/Ordres.svelte';
  import * as api from '../lib/api.js';
  import { survol } from '../lib/bulle.svelte.js';
  import { argent, etat } from '../lib/etat.svelte.js';
  import { heure, instant, nombre, pluriel, quand, ton } from '../lib/format.js';
  let s = $state.raw(null), erreur = $state(''), vue = $state('systemes'), infos = $state(false), ouvert = $state.raw(null);
  const lire = () => api.supervision().then((r) => { s = r; erreur = ''; }).catch((x) => (erreur = x.message));
  $effect(() => { lire(); const t = setInterval(() => !document.hidden && lire(), 20_000); return () => clearInterval(t); });
  const MOTS = { ok: 'Tout est au vert', info: 'Tout tourne', surveiller: 'À surveiller', agir: 'À réparer' };
  const euros = (v, signe) => (etat.unites ? '—' : argent(v, signe));
  const age = (a) => (a === null || a === undefined ? 'jamais' : a < 60 ? 'à l’instant' : a < 5400 ? `${nombre(a / 60)} min` : a < 129600 ? `${nombre(a / 3600)} h` : `${nombre(a / 86400)} jours`);
  const familles = $derived.by(() => { const m = new Map(); for (const t of s?.taches ?? []) m.set(t.famille, [...(m.get(t.famille) ?? []), t]); return [...m]; });
  const plusieurs = $derived(new Set((s?.taches ?? []).map((t) => t.job).filter((j, i, l) => l.indexOf(j) !== i)));
  const H = $derived((s?.histoire ?? []).filter((x) => infos || x.niveau !== 'info')), nInfos = $derived((s?.histoire ?? []).length - (s?.histoire ?? []).filter((x) => x.niveau !== 'info').length);
  /** La bankroll sur trente jours, en un trait. */
  function trait(l) { const v = l.map((x) => x[1]), a = Math.min(...v), e = Math.max(...v) - a || 1; return v.map((y, i) => `${i ? 'L' : 'M'}${((i / (v.length - 1)) * 100).toFixed(1)} ${(28 - ((y - a) / e) * 26).toFixed(1)}`).join(''); }
  const NIV = { agir: 'À réparer', surveiller: 'À surveiller', info: 'Info' };
</script>

<div class="tout">
  <div class="nav2"><h1>Supervision</h1>{#if s}<span class="etat {s.niveau}" role="status"><Icone nom={s.niveau === 'ok' || s.niveau === 'info' ? 'ok' : 'alerte'} taille={16} trait={2} />{MOTS[s.niveau]}</span>{/if}</div>
  {#if erreur}<div class="ct err" role="alert">{erreur}</div>{/if}
  {#if !s}{#if !erreur}<div class="ct err">Lecture…</div>{/if}{:else}
  {#if s.points.length}<div class="ct"><ul class="points">{#each s.points as p, i (i)}<li class={p.niveau}><span class="ic"><Icone nom="alerte" taille={18} trait={1.8} /></span><p><b>{p.titre}</b><small>{[p.serveur, p.detail].filter(Boolean).join(', ')}</small>{#if p.raison}<small>{p.raison}</small>{/if}</p></li>{/each}</ul></div>{/if}

  <div class="trio">{#each s.comptes as c (c.compte)}<section class="ct compte" aria-label={c.nom}>
    <div class="qui"><h2>{c.nom}</h2><span class="robot {c.niveau}" {@attach survol(() => ({ titre: c.serveur, lignes: [['Dernier signe du robot', age(c.age)], ['Matchs suivis', nombre(c.suivis)]] }))}><i></i>{c.niveau === 'ok' ? 'Robot actif' : c.dit}</span></div>
    {#if !c.lu}<p class="discret">Ses paris sont illisibles pour l’instant.</p>{:else}
    <div class="sous"><b class="bank">{euros(c.bankroll, false)}</b>{#if c.courbe.length > 1 && !etat.unites}<svg viewBox="0 0 100 30" preserveAspectRatio="none" role="img" aria-label="Bankroll sur {c.courbe.length} jours"><path d={trait(c.courbe)} /></svg>{/if}</div>
    <dl><div><dt>Aujourd’hui</dt><dd class={etat.unites ? '' : ton(c.gain_jour)}>{euros(c.gain_jour, true)}</dd><dd class="s">{pluriel(c.regles_jour, 'pari')}</dd></div>
      <div><dt>Saison {c.saison}</dt><dd class={etat.unites ? '' : ton(c.gain_saison)}>{euros(c.gain_saison, true)}</dd><dd class="s">{pluriel(c.paris_saison, 'pari')}</dd></div>
      <div><dt>En cours</dt><dd>{nombre(c.en_cours)}</dd><dd class="s">{c.en_cours ? euros(c.engage, false) : 'rien'}</dd></div></dl>
    <p class="discret">Dernier pari posé : {c.dernier ? quand(instant(c.dernier), instant(s.maintenant)) : 'aucun'}</p>{/if}
  </section>{/each}</div>

  <Ordres />

  <div class="ct barre"><Onglets nom="Supervision" options={[['systemes', 'Systèmes'], ['histoire', 'Ces derniers jours'], ['journaux', 'Journaux en direct']]} valeur={vue} changer={(v) => (vue = v)} /></div>

  {#if vue === 'systemes'}
    <div class="familles">
      <section class="ct"><h3><Emo de="Serveurs" />Serveurs</h3><ul>{#each s.serveurs as x (x.noeud)}<li><i class={x.age !== null && x.age < 1800 ? 'ok' : 'agir'}></i><span>{x.nom}</span><small>{x.libre === null ? age(x.age) : `${nombre(x.libre)} Go libres`}</small></li>{/each}</ul></section>
      {#each familles as [f, l] (f)}<section class="ct"><h3><Emo de={f} />{f}</h3><ul>{#each l as t (t.job + t.noeud)}<li class={t.niveau} {@attach survol(() => ({ titre: t.nom, sous: t.dit || undefined, lignes: [['Où', t.serveur], ['Dernier signe', age(t.age)], ...(t.duree === null ? [] : [['Durée', t.duree < 120 ? `${nombre(t.duree)} s` : `${nombre(t.duree / 60)} min`]]), ['Tâche', t.job]] }), null, null, 'dessus')}><i class={t.niveau}></i><span>{t.nom}{#if plusieurs.has(t.job)}{' '}<em>{t.serveur.replace('Serveur ', '')}</em>{/if}</span><small>{age(t.age)}</small></li>{/each}</ul></section>{/each}
    </div>
  {:else if vue === 'histoire'}
    <div class="ct"><header><h2><Emo de="Alertes et pannes" />Alertes et pannes</h2><button type="button" class="pp" aria-pressed={infos} onclick={() => (infos = !infos)}>Avec les infos<small>{nInfos}</small></button></header>
      <Table colonnes={[{ cle: 'quand', nom: 'Quand', val: (x) => x.quand, ecrire: (x) => quand(instant(x.quand), instant(s.maintenant)), gauche: true, ton: () => 'discret' }, { cle: 'titre', nom: 'Quoi', val: (x) => x.titre, ecrire: (x) => x.titre, gauche: true, fort: true, ton: (x) => ({ agir: 'r', surveiller: 'a' })[x.niveau] ?? '' }, { cle: 'serveur', nom: 'Où', val: (x) => x.serveur, ecrire: (x) => x.serveur, gauche: true, large: true }, { cle: 'dure', nom: 'Durée', ecrire: (x) => (x.ouverte ? 'en cours' : (x.dure ?? '—')), large: true }]} lignes={H} cle={(x) => x.quand + x.titre + x.serveur + x.detail} clic={(x) => (ouvert = x)} nom="supervision" vide="Rien à signaler depuis huit jours." /></div>
  {:else}<Journal serveurs={s.serveurs} />{/if}
  <p class="discret lu">Lu à {heure(instant(s.maintenant))}</p>{/if}
</div>
{#if ouvert}<Feuille nom={ouvert.titre} haut={ouvert} fermer={() => (ouvert = null)}><h2 class="titre">{ouvert.titre}</h2><p class="discret">{NIV[ouvert.niveau]}, {ouvert.serveur}, {quand(instant(ouvert.quand), instant(s.maintenant))}</p>
  <div class="suite">{#if ouvert.detail}<p>{ouvert.detail}</p>{/if}{#if ouvert.action}<h3>Ce que l’alerte conseille</h3><p>{ouvert.action}</p>{/if}<h3>{ouvert.ouverte ? 'Toujours en cours' : ouvert.dure ? `A duré ${ouvert.dure}` : 'Un fait isolé'}</h3></div></Feuille>{/if}

<style>
  .err { padding: 20px var(--bord); color: var(--e2); } ul { list-style: none; margin: 0; padding: 0; } .lu { text-align: right; }
  .etat { display: inline-flex; align-items: center; gap: 8px; height: 36px; padding: 0 15px; border-radius: 99px; font-weight: 600; --t: var(--vert); background: color-mix(in srgb, var(--t) 15%, transparent); color: var(--t); } .etat.surveiller { --t: var(--ambre); } .etat.agir { --t: var(--rouge); }
  .points { padding: 12px var(--bord); } .points li { display: flex; gap: 16px; align-items: center; padding: 11px 0; --t: var(--bleu); } .points .surveiller { --t: var(--ambre); } .points .agir { --t: var(--rouge); } .ic { width: 40px; height: 40px; border-radius: 14px; display: grid; place-items: center; flex: none; background: color-mix(in srgb, var(--t) 15%, transparent); color: var(--t); } .points small { display: block; overflow-wrap: anywhere; } .points p { min-width: 0; }
  .trio { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: var(--ecart); } .compte { padding: 20px var(--bord); display: grid; gap: 12px; align-content: start; } .qui { display: flex; align-items: center; justify-content: space-between; gap: 10px; } .robot { display: inline-flex; align-items: center; gap: 8px; color: var(--e2); font-size: 15px; text-align: right; }
  i { width: 9px; height: 9px; border-radius: 50%; flex: none; background: var(--vert); } .robot.agir i, i.agir { background: var(--rouge); } .robot.surveiller i, i.surveiller { background: var(--ambre); } .robot.info i, i.info { background: var(--bleu); } .robot.agir { color: var(--rouge); }
  .sous { display: flex; align-items: center; gap: 18px; } .bank { font-size: clamp(28px, 2.4vw, 38px); font-weight: 700; letter-spacing: -0.03em; white-space: nowrap; line-height: 1.15; } svg[role='img'] { flex: 1; min-width: 0; height: 36px; } path { fill: none; stroke: var(--bleu-clair); stroke-width: 2; vector-effect: non-scaling-stroke; stroke-linejoin: round; }
  dl { display: grid; grid-template-columns: repeat(3, auto); justify-content: space-between; gap: 10px; margin: 0; } dt { color: var(--e3); font-size: 15px; white-space: nowrap; } dd { margin: 0; font-size: 17px; font-weight: 600; white-space: nowrap; } dd.s { font-size: 15px; font-weight: 400; color: var(--e2); }
  .familles { columns: 3; column-gap: var(--ecart); } .familles section { break-inside: avoid; margin-bottom: var(--ecart); padding: 18px 0 12px; } h3 { font-size: 16px; font-weight: 600; padding: 0 var(--bord) 8px; } .familles li { display: flex; align-items: center; gap: 12px; min-height: 38px; padding: 0 var(--bord); transition: background 0.18s; } .familles li:hover { background: var(--survol); } .familles span { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } .familles li small { margin-left: auto; color: var(--e3); white-space: nowrap; } .familles .agir span { color: var(--rouge); } .familles .surveiller span { color: var(--ambre); } em { font-style: normal; color: var(--e3); }
  .titre { font-size: 24px; padding-right: 40px; } .suite { display: grid; gap: 10px; padding-top: 18px; overflow-wrap: anywhere; } .suite h3 { padding: 8px 0 0; }
  @media (max-width: 1240px) { .familles { columns: 2; } } @media (max-width: 1100px) { .trio { grid-template-columns: minmax(0, 1fr); } } @media (max-width: 700px) { .familles { columns: 1; } .familles li { min-height: 44px; } .points { padding: 8px 14px; } }
</style>
