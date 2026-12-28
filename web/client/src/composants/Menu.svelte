<script>
  // Le menu et, sur les pages d'analyse, les filtres. Dix entrees au lieu de
  // treize : ce qui repondait a la meme question vit desormais ensemble.
  import Bascule from './Bascule.svelte';
  import Curseur from './Curseur.svelte';
  import Icone from './Icone.svelte';
  import { argent, etat } from '../lib/etat.svelte.js';
  import { cote, date, heure, instant, jourDe, nombre } from '../lib/format.js';
  import { MENU } from '../lib/pages.js';
  let plus = $state(false);
  const compte = $derived({ 'paris-en-cours': etat.suivi?.en_cours.length, 'matchs-a-venir': etat.occasions.length, sante: etat.alertes.length });
  const filtrable = $derived(MENU.flatMap((g) => g.pages).find((p) => p.cle === etat.page)?.filtres);
  const ici = $derived(jourDe(etat.maintenant)), niveaux = $derived([...new Set(etat.paris.map((o) => o.niveau))].filter(Boolean).sort());
  const estPeriode = (n) => etat.f.per?.[0] === ici - n + 1 && etat.f.per?.[1] === ici;
  const caches = $derived((etat.f.niveau.length ? 1 : 0) + (etat.f.ratio.length ? 1 : 0) + (etat.f.marge ? 1 : 0));
</script>

{#snippet puces(cle, valeurs, ecrire = (v) => v)}
  <div class="puces">{#each valeurs as v (v)}<button type="button" aria-pressed={etat.f[cle].includes(v)} onclick={() => etat.basculer(cle, v)}>{ecrire(v)}</button>{/each}</div>
{/snippet}

<aside class={{ la: etat.menu }}>
  <div class="moi"><svg viewBox="0 0 160 157" width="28" height="28" role="img" aria-label="TeNNet"><g fill="none" stroke="#0cc39d" stroke-width="6"><path d="M58 41 67 58H76M37 57l15 9.500H76M17 77H76M37 97.500 52 87H76M58 111l9-16H76" /></g><path fill="#12c79e" fill-rule="evenodd" d="M80 16Q80 4 91 4C128 7 155 39 155 78.500S128 150 91 153Q80 153 80 141ZM131 23Q90 79 131 137 101 79 131 23Z" /></svg>
    <span><b>{etat.nom}</b>{#if etat.suivi?.bankroll && !etat.unites}<small class="br">{argent(etat.suivi.bankroll, false, 0)}</small>{/if}</span>
    <button type="button" aria-label="Se déconnecter" title="Se déconnecter" onclick={() => etat.sortir()}><Icone nom="sortir" taille={18} /></button></div>

  <nav aria-label="Pages">
    {#each MENU as groupe (groupe.nom)}
      <p>{groupe.nom}</p>
      {#each groupe.pages as p (p.cle)}
        <a href="#{p.cle}" aria-current={etat.page === p.cle ? 'page' : undefined} onclick={() => (etat.menu = false)}><Icone nom={p.icone} />{p.nom}{#if compte[p.cle]}<em class={{ alerte: p.cle === 'sante' }}>{compte[p.cle]}</em>{/if}</a>
      {/each}
    {/each}
  </nav>

  <div class="reglages">
    {#if etat.suivi?.saisons.length}<label>Saison<select value={etat.saison} onchange={(e) => etat.charger(e.currentTarget.value)}>{#each [...etat.suivi.saisons, ...(etat.suivi.saisons.length > 1 ? ['Toutes'] : [])] as s (s)}<option value={s}>{s}</option>{/each}</select></label>{/if}
    {#if filtrable}
      <h3>Période<span>{etat.f.per ? (etat.f.per[0] === etat.f.per[1] ? date(etat.f.per[0]) : `${date(etat.f.per[0])} au ${date(etat.f.per[1])}`) : ''}</span></h3>
      <div class="puces"><button type="button" aria-pressed={!etat.f.per} onclick={() => (etat.f.per = null)}>Tout</button>{#each [7, 30, 90] as n (n)}<button type="button" aria-pressed={estPeriode(n)} onclick={() => (etat.f.per = estPeriode(n) ? null : [ici - n + 1, ici])}>{n} j</button>{/each}</div>
      <h3>Compétition</h3>{@render puces('circuit', ['ATP', 'WTA', 'Doubles'])}
      <h3>Surface</h3>{@render puces('surface', ['Dur', 'Terre battue', 'Gazon'], (v) => (v === 'Terre battue' ? 'Terre' : v))}
      <Curseur nom="Cote" bornes={etat.bornes.cote} valeur={etat.f.cote} pas={0.05} ecrire={cote} changer={(v) => (etat.f.cote = v)} />
      <button type="button" class="deplier" aria-expanded={plus} onclick={() => (plus = !plus)}>{plus ? 'Moins de filtres' : 'Plus de filtres'}{#if !plus && caches} ({caches}){/if}<Icone nom={plus ? 'haut' : 'bas'} taille={14} /></button>
      {#if plus}
        <Curseur nom="ROI attendu" bornes={etat.bornes.marge} valeur={etat.f.marge} pas={0.5} ecrire={(v) => `${nombre(v, 1)} %`} changer={(v) => (etat.f.marge = v)} />
        <h3>Type de tournoi</h3>{@render puces('niveau', niveaux)}
        <h3>Ratio odds</h3>{@render puces('ratio', ['Oui', 'Non'])}
      {/if}
      {#if etat.poses}<button type="button" class="bt" onclick={() => etat.effacer()}>Tout remettre</button>{/if}
    {/if}
    <Bascule allume={etat.unites} changer={() => etat.basculerUnites()}>Masquer les euros</Bascule>
    <button type="button" class="relire" disabled={etat.occupe} onclick={() => etat.charger()}><Icone nom="relire" />{etat.occupe ? 'Lecture…' : 'Actualiser'}{#if etat.suivi}<small>lu à {heure(instant(etat.suivi.maintenant))}</small>{/if}</button>
  </div>
</aside>
{#if etat.menu}<button type="button" class="voile" aria-label="Fermer le menu" onclick={() => (etat.menu = false)}></button>{/if}

<style>
  aside { position: fixed; inset: 0 auto 0 0; width: 252px; overflow-y: auto; background: var(--menu); border-right: 1px solid var(--trait); padding: 16px 14px 24px; scrollbar-width: thin; scrollbar-color: #333845 transparent; }
  .moi { display: flex; align-items: center; gap: 10px; padding: 0 8px 8px; } .moi span { flex: 1; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; } .moi button { width: 34px; height: 34px; display: grid; place-items: center; color: var(--e2); border-radius: 8px; } .moi button:hover { color: #fff; background: var(--leve); }
  .br { margin-left: 8px; } nav p { color: var(--e3); font-size: 14px; padding: 10px 10px 3px; }
  a { display: flex; align-items: center; gap: 11px; height: 34px; padding: 0 10px; border-radius: 8px; color: #c8ccd5; text-decoration: none; } a:hover { background: var(--leve); } a[aria-current] { background: rgb(255 255 255 / 0.12); color: #fff; font-weight: 600; }
  em { margin-left: auto; font-style: normal; font-weight: 400; font-size: 14px; line-height: 20px; padding: 0 8px; border-radius: 99px; background: rgb(50 178 150 / 0.2); color: #6fdcc4; } em.alerte { background: rgb(251 191 36 / 0.18); color: var(--ambre); }
  .reglages { border-top: 1px solid var(--trait); margin-top: 14px; padding: 14px 10px 0; display: grid; align-content: start; } label { display: flex; align-items: center; justify-content: space-between; color: var(--e2); } select { width: 116px; color: var(--encre); }
  h3 { font-size: 15px; font-weight: 400; color: var(--e2); margin: 12px 0 6px; display: flex; justify-content: space-between; gap: 8px; white-space: nowrap; } h3 span { color: var(--vert); }
  .deplier { display: flex; align-items: center; gap: 6px; min-height: 36px; color: var(--e2); } .deplier:hover { color: #fff; } .reglages .bt { margin: 14px 0 4px; } .reglages > :global(button[role='switch']) { margin-top: 10px; }
  .relire { display: flex; align-items: center; gap: 9px; min-height: 36px; color: #c8ccd5; } .relire:hover { color: #fff; } .relire small { margin-left: auto; } .voile { display: none; }
  @media (max-width: 900px) { aside { width: 292px; z-index: 30; transform: translateX(-102%); visibility: hidden; transition: transform 0.22s, visibility 0s 0.22s; } .la { transform: none; visibility: visible; transition: transform 0.22s; } .voile { display: block; position: fixed; inset: 0; background: rgb(0 0 0 / 0.62); z-index: 29; } a { height: 44px; } .relire, .deplier { min-height: 44px; } .moi button { width: 44px; height: 44px; } }
</style>
