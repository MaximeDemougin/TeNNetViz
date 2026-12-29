<script>
  // Ce qui reste vraiment : les gains des paris, moins ce que l'on paie pour les
  // faire. Chacun note ses frais, une fois ; un abonnement se compte tout seul.
  import Emo from './Emo.svelte';
  import { etat } from '../lib/etat.svelte.js';
  import * as api from '../lib/api.js';
  import { NBSP, date, instant, jourDe, nombre, ton } from '../lib/format.js';
  let { c, change } = $props();
  const NEUF = () => ({ id: null, nom: '', montant: '', chaque: 'mois', debut: new Date(etat.maintenant).toISOString().slice(0, 10), fin: '' }), TOUS = { mois: 'par mois', an: 'par an', fois: 'une fois' };
  let f = $state(null), erreur = $state(''), occupe = $state(false);
  const euros = (v, signe = false, d = Number.isInteger(v) ? 0 : 2) => nombre(v, d, signe) + NBSP + '€', jour = (iso) => date(jourDe(instant(iso)), true);
  const an = $derived(/^\d+$/.test(etat.saison ?? '') ? etat.saison : null);
  const payes = $derived(c.paiements.filter(([j]) => !an || j.startsWith(an))), total = $derived(payes.reduce((a, p) => a + p[1], 0));
  const deux = $derived(new Map(c.frais.map((x) => [x.id, payes.filter((p) => p[2] === x.id).reduce((a, p) => a + p[1], 0)])));
  // Toute la saison, sans les filtres : un serveur ne se paie pas par surface.
  const gains = $derived(etat.paris.reduce((a, o) => a + o.brut.gain, 0)), reste = $derived(gains - total);
  async function tenter(p) { if (occupe) return; occupe = true; try { change(await p()); f = null; erreur = ''; } catch (x) { erreur = x.message; } finally { occupe = false; } }
  function enregistrer(e) {
    e.preventDefault();
    const montant = Number(String(f.montant).replace(/[\s€]/g, '').replace(',', '.'));
    if (!(montant > 0)) { erreur = 'Écris un montant, par exemple 12,50.'; return; }
    if (!f.debut) { erreur = 'Choisis une date.'; return; }
    tenter(() => api.noterUnFrais({ id: f.id, nom: f.nom, montant, chaque: f.chaque, debut: f.debut, fin: f.chaque === 'fois' ? null : f.fin || null }));
  }
  const modifier = (x) => { f = f?.id === x.id ? null : { ...x, montant: String(x.montant).replace('.', ','), fin: x.fin ?? '' }; erreur = ''; };
</script>

{#snippet formulaire()}<form onsubmit={enregistrer}>
  <p><label for="f-nom">Nom</label><input id="f-nom" class="champ" required maxlength="60" autocomplete="off" placeholder="Serveur 1" bind:value={f.nom} /></p>
  <p><label for="f-montant">Montant en euros</label><input id="f-montant" class="champ" required inputmode="decimal" autocomplete="off" maxlength="12" bind:value={f.montant} /></p>
  <p><label for="f-chaque">Payé</label><select id="f-chaque" class="champ" bind:value={f.chaque}><option value="mois">chaque mois</option><option value="an">chaque an</option><option value="fois">une fois</option></select></p>
  <p><label for="f-debut">{f.chaque === 'fois' ? 'Le' : 'Depuis le'}</label><input id="f-debut" class="champ" type="date" required bind:value={f.debut} /></p>
  {#if f.chaque !== 'fois'}<p><label for="f-fin">Jusqu’au (vide : toujours payé)</label><input id="f-fin" class="champ" type="date" bind:value={f.fin} /></p>{/if}
  {#if erreur}<p class="r" role="alert">{erreur}</p>{/if}
  <div><button type="submit" class="bt" disabled={occupe}>Enregistrer</button>{#if f.id !== null}<button type="button" class="bt" disabled={occupe} onclick={() => tenter(() => api.retirerUnFrais(f.id))}>Supprimer</button>{/if}<button type="button" class="bt" onclick={() => { f = null; erreur = ''; }}>Annuler</button></div>
</form>{/snippet}

<div class="ct bilan"><header><h2><Emo de="Bilan" />Bilan {an ?? 'de toutes les saisons'}</h2>{#if !etat.unites && !f}<button type="button" class="bt" onclick={() => { f = NEUF(); erreur = ''; }}>Ajouter un frais</button>{/if}</header>
  {#if etat.unites}<p class="dit">Ces montants sont en euros : repasse en euros dans les réglages pour les voir.</p>
  {:else}
    <dl class="tab"><div><dt>Gains des paris</dt><dd class={ton(gains)}>{euros(gains, true, 0)}</dd></div><div><dt>Frais</dt><dd>{total ? euros(-total, true, 0) : euros(0)}</dd></div><div class="reste"><dt>Il te reste</dt><dd class={ton(reste)}>{euros(reste, true, 0)}</dd></div></dl>
    {#if f && f.id === null}{@render formulaire()}{/if}
    {#if c.frais.length}<ul>{#each c.frais as x (x.id)}<li>
      <p><span>{x.nom}<small>{euros(x.montant)} {TOUS[x.chaque]}, {x.chaque === 'fois' ? `le ${jour(x.debut)}` : `depuis le ${jour(x.debut)}`}{x.fin ? `, jusqu’au ${jour(x.fin)}` : ''}</small></span><b class="tab">{euros(deux.get(x.id))}</b><button type="button" class="bt" aria-label="Modifier {x.nom}" aria-expanded={f?.id === x.id} onclick={() => modifier(x)}>Modifier</button></p>
      {#if f?.id === x.id}{@render formulaire()}{/if}
    </li>{/each}</ul>{:else if !f}<p class="dit">Note tes serveurs, abonnements et autres dépenses : un abonnement se compte tout seul, chaque mois.</p>{/if}
  {/if}
</div>

<style>
  .dit { color: var(--e2); padding: 0 var(--bord) 22px; } .r { color: var(--rouge); } dl { padding: 0 var(--bord) 14px; margin: 0; } dl div { display: flex; justify-content: space-between; align-items: center; min-height: 40px; } dt { color: var(--e2); } dd { margin: 0; font-weight: 600; } .reste { border-top: 1px solid var(--voile3); margin-top: 6px; padding-top: 6px; } .reste dt { color: var(--encre); } .reste dd { font-size: 20px; }
  .v { color: var(--vert); } dd.r { color: var(--rouge); } ul { padding: 0 var(--bord) 12px; } li { border-top: 1px solid var(--voile1); } li p { display: flex; align-items: center; gap: 16px; min-height: 62px; } li span { flex: 1; min-width: 0; overflow-wrap: anywhere; } li b { white-space: nowrap; } small { display: block; color: var(--e2); }
  form { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 14px; padding: 4px var(--bord) 22px; align-items: end; } li form { padding-inline: 0; } form p { display: block; min-height: 0; } form .champ { width: 100%; min-width: 0; color-scheme: dark; } form div, form .r { grid-column: 1 / -1; display: flex; flex-wrap: wrap; gap: 10px; }
</style>
