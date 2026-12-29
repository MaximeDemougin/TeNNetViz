<script>
  // Le solde jour par jour, et ce qui y est entre ou sorti sans etre un pari.
  // Le site le repere seul : on peut corriger un montant, ou dire que ce n'en est pas un.
  import Bilan from './Bilan.svelte';
  import Emo from './Emo.svelte';
  import Graphe from './Graphe.svelte';
  import * as api from '../lib/api.js';
  import { etat } from '../lib/etat.svelte.js';
  import { MOIS, NBSP, date, heure, instant, jourDe, nombre } from '../lib/format.js';
  let c = $state.raw(null), erreur = $state(''), ouvert = $state(null), montant = $state(''), occupe = $state(false), tous = $state(false);
  $effect(() => { api.caisse().then((r) => (c = r)).catch((x) => (erreur = x.message)); });
  // De vrais euros, toujours : un depot ne se compte pas en mises.
  const euros = (v, signe = false, d = 0) => nombre(v, d, signe) + NBSP + '€';
  const L = $derived([...(c?.mouvements ?? [])].reverse()), vrais = $derived(L.filter((m) => m.montant)), ecartes = $derived(L.length - vrais.length);
  const points = $derived((c?.courbe ?? []).map(([j, v]) => [jourDe(instant(j)), v]));
  const mois = $derived.by(() => { if (!points.length) return []; const x = new Date(points[0][0] * 864e5), out = []; for (let i = 0; i < 60; i++) { const j = jourDe(Date.UTC(x.getUTCFullYear(), x.getUTCMonth() + i, 1)); if (j > points.at(-1)[0]) break; out.push([j, MOIS[(x.getUTCMonth() + i) % 12]]); } return out; });
  const marques = $derived(vrais.map((m) => { const j = jourDe(instant(m.t)), y = points.find((p) => p[0] === j)?.[1]; return y === undefined ? null : { x: j, y, bas: y, haut: y, titre: [[date(j), dire(m)]] }; }).filter(Boolean));
  const dire = (m) => `${m.exact ? '' : 'environ '}${euros(m.montant, true, Number.isInteger(m.montant) ? 0 : 2)}`;
  function ouvrir(m) { ouvert = ouvert === m.t ? null : m.t; montant = m.montant ? String(Math.abs(m.montant)).replace('.', ',') : ''; erreur = ''; }
  async function corriger(m, v) { if (occupe) return; occupe = true; try { c = await api.corrigerMouvement(m.t, v); ouvert = null; erreur = ''; } catch (x) { erreur = x.message; } finally { occupe = false; } }
  function enregistrer(e, m) { e.preventDefault(); const v = Number(montant.replace(/[\s€]/g, '').replace(',', '.')); if (!(v > 0)) { erreur = 'Écris un montant, par exemple 500.'; return; } corriger(m, m.sens * v); }
</script>

{#if c}<Bilan {c} change={(r) => (c = r)} />{/if}
<div class="ct caisse"><header><h2><Emo de="Dépôts et retraits" />Dépôts et retraits</h2>{#if c?.depuis}<p class="discret">depuis le {date(jourDe(instant(c.depuis)), true)}</p>{/if}</header>
  {#if erreur}<p class="dit r" role="alert">{erreur}</p>{/if}
  {#if etat.unites}<p class="dit">Ces montants sont en euros : repasse en euros dans les réglages pour les voir.</p>
  {:else if c && !c.depuis}<p class="dit">Le relevé du solde vient de commencer. Reviens dans un jour ou deux.</p>
  {:else if c}
    <p class="totaux tab"><span>Déposé <b>{euros(c.depose)}</b></span><span>Retiré <b>{euros(c.retire)}</b></span><span>Solde <b>{euros(c.solde)}</b></span></p>
    {#if points.length > 1}<div class="gr"><Graphe nom="Solde au plus haut de chaque jour" hauteur={230} ecrireY={(v) => euros(v)} series={[{ nom: 'Solde', points, couleur: 'var(--bleu)', large: 2 }]} points={marques} reperesX={mois} lire={(x) => { const p = points.reduce((a, b) => (Math.abs(b[0] - x) < Math.abs(a[0] - x) ? b : a)); return { x: p[0], texte: `${date(p[0])} : ${euros(p[1])}` }; }} /></div>{/if}
    {#if (tous ? L : vrais).length}<ul>{#each tous ? L : vrais as m (m.t)}<li>
      <p><span>{m.montant ? (m.montant > 0 ? 'Dépôt' : 'Retrait') : 'Écarté'}<small>{date(jourDe(instant(m.t)), true)}, {heure(instant(m.t))}</small></span><b class="tab">{m.montant ? dire(m) : ''}</b><button type="button" class="bt" aria-expanded={ouvert === m.t} onclick={() => ouvrir(m)}>Corriger</button></p>
      {#if ouvert === m.t}<form onsubmit={(e) => enregistrer(e, m)}><label class="cache" for="montant">Montant en euros</label><input id="montant" inputmode="decimal" autocomplete="off" maxlength="12" placeholder="Montant en euros" bind:value={montant} /><button type="submit" class="bt" disabled={occupe}>Enregistrer</button>{#if m.montant}<button type="button" class="bt" disabled={occupe} onclick={() => corriger(m, 0)}>Ce n’en est pas un</button>{/if}{#if m.corrige}<button type="button" class="bt" disabled={occupe} onclick={() => corriger(m, null)}>Annuler ma correction</button>{/if}</form>{/if}
    </li>{/each}</ul>{:else}<p class="dit">Aucun mouvement repéré.</p>{/if}
    {#if ecartes}<button type="button" class="bt voir" onclick={() => (tous = !tous)}>{tous ? 'Cacher les écartés' : `Voir les écartés (${ecartes})`}</button>{/if}
    <p class="dit">Repérés d’après le solde, en une demi-journée au moins. Sous 500{NBSP}€, certains peuvent lui échapper.</p>
  {/if}
</div>

<style>
  .totaux { display: flex; flex-wrap: wrap; gap: 6px 28px; padding: 0 var(--bord) 14px; color: var(--e2); } .totaux b { color: var(--encre); margin-left: 5px; } .gr { padding: 0 16px 12px 10px; } .dit { color: var(--e2); padding: 0 var(--bord) 20px; } .r { color: var(--rouge); }
  ul { padding: 0 var(--bord) 12px; } li + li { border-top: 1px solid var(--voile1); } li p { display: flex; align-items: center; gap: 16px; min-height: 62px; } li span { flex: 1; } li b { white-space: nowrap; } small { display: block; color: var(--e2); }
  form { display: flex; flex-wrap: wrap; gap: 10px; padding: 0 0 16px; } input { flex: 1 1 150px; min-width: 0; height: 44px; padding: 0 16px; border-radius: 14px; background: var(--leve); } .voir { margin: 0 var(--bord) 16px; }
</style>
