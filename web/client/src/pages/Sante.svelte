<script>
  import Pli from '../composants/Pli.svelte';
  import Retour from '../composants/Retour.svelte';
  import Segments from '../composants/Segments.svelte';
  import Suite from '../composants/Suite.svelte';
  import * as api from '../lib/api.js';
  import { sansAccents } from '../lib/calculs.js';
  import { etat } from '../lib/etat.svelte.js';
  import { instant, nombre, pluriel, quand } from '../lib/format.js';
  let s = $state.raw(null), c = $state.raw(null), erreur = $state(''), q = $state(''), vus = $state('jamais'), n = $state(20);
  const debut = $derived(`${/^\d+$/.test(etat.saison) ? etat.saison : new Date(etat.maintenant).getUTCFullYear()}-01-01`);
  $effect(() => { etat.suivi; api.sante().then((r) => (s = r)).catch((x) => (erreur = x.message)); });
  $effect(() => { const d = debut; c = null; api.couverture(d).then((r) => d === debut && (c = r)).catch((x) => (erreur = x.message)); });
  const J = $derived(c?.joueurs ?? []), total = $derived(J.reduce((a, j) => a + j.matchs, 0)), trouves = $derived(J.reduce((a, j) => a + j.trouves, 0)), jamais = $derived(J.filter((j) => !j.trouves)), partiels = $derived(J.filter((j) => j.trouves && j.trouves < j.matchs));
  const V = $derived((vus === 'jamais' ? jamais : partiels).filter((j) => sansAccents(j.joueur).includes(sansAccents(q.trim()))).sort((a, b) => b.matchs - b.trouves - (a.matchs - a.trouves)));
  const ordre = { agir: 0, surveiller: 1, ok: 2 }, points = $derived([...etat.suivi.points].sort((a, b) => ordre[a.niveau] - ordre[b.niveau]));
</script>

<div class="page">
  <Retour titre={etat.alertes.length ? `${pluriel(etat.alertes.length, 'point')} à vérifier` : 'Tout va bien'} chemin={false} />
  {#if erreur}<p class="vide" role="alert">{erreur}</p>{/if}
  <ul>{#each points as p, i (i)}<li class={['etat', p.niveau]}><i></i><span>{p.titre}{#if p.detail && !(etat.unites && p.detail.includes('€'))}<small>{p.detail}</small>{/if}</span></li>{/each}</ul>
  <div>
    {#if s}<Pli titre="Matchs pas encore réglés" aide={s.retards.length ? `${pluriel(s.retards.length, 'match')} en attente` : 'Aucun en retard'}>{#each s.retards as x, i (i)}<p class="l {x.circuit}"><i class="point"></i><span>{x.match}<small>{quand(instant(x.quand), etat.maintenant)}</small></span><b class={x.heures > 24 ? 'r' : ''}>{nombre(x.heures)} h</b></p>{:else}<p class="vide">Rien à montrer.</p>{/each}</Pli>
      <Pli titre="Dans l’heure, sans marché OrbitX" aide={s.orphelins === null ? 'Illisible pour l’instant' : s.orphelins.length ? pluriel(s.orphelins.length, 'match') : 'Tous ont leur marché'}>{#each s.orphelins ?? [] as x, i (i)}<p class="l {x.circuit}"><i class="point"></i><span>{x.match}<small>{x.tournoi}</small></span><b>{quand(instant(x.quand), etat.maintenant)}</b></p>{:else}<p class="vide">Rien à montrer.</p>{/each}</Pli>{/if}
    {#if c}<Pli titre="Joueurs mal trouvés sur OrbitX" aide="{total ? nombre((trouves / total) * 100, 1) : '—'} % des matchs trouvés depuis janvier"><p class="phrase">Un joueur absent est le plus souvent écrit autrement sur OrbitX. {pluriel(c.hors_perimetre, 'match')} ne {c.hors_perimetre > 1 ? 'comptent' : 'compte'} pas : pas de cote, pas de prédiction, ou trop loin.</p>
      <div class="outils"><Segments nom="Joueurs" options={[['jamais', 'Jamais trouvés', jamais.length], ['partiels', 'En partie', partiels.length]]} valeur={vus} changer={(v) => { vus = v; n = 20; }} /><input class="champ" type="search" placeholder="Chercher un joueur" aria-label="Chercher un joueur" bind:value={q} /></div>
      {#each V.slice(0, n) as j, i (i)}<p class="l {j.circuit}"><i class="point"></i><span>{j.joueur}</span><b>{nombre(j.matchs - j.trouves)} sur {nombre(j.matchs)}</b></p>{:else}<p class="vide">Aucun joueur ici.</p>{/each}<Suite reste={V.length - n} plus={() => (n += 30)} /></Pli>{/if}
  </div>
</div>

<style> .etat { display: flex; gap: 16px; padding: 11px 0; font-size: 18px; } .etat > i { width: 10px; height: 10px; margin-top: 8px; border-radius: 50%; flex: none; background: var(--vert); } .surveiller > i { background: var(--ambre); } .agir > i { background: var(--rouge); } small { display: block; font-size: 15.500px; } .l { display: grid; grid-template-columns: 9px minmax(0, 1fr) auto; gap: 16px; align-items: center; min-height: 56px; } .l b { font-weight: 500; color: var(--e2); } .l b.r { color: var(--rouge); } .outils { display: flex; justify-content: space-between; flex-wrap: wrap; gap: 12px; margin: 16px 0 6px -16px; } .champ { margin-left: 16px; } </style>
