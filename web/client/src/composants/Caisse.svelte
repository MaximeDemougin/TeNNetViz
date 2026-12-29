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
  let note = $state(null);
  const euros = (v, signe = false, d = 0) => nombre(v, d, signe) + NBSP + '€';
  const L = $derived([...(c?.mouvements ?? [])].reverse()), vrais = $derived(L.filter((m) => m.montant)), ecartes = $derived(L.length - vrais.length);
  const points = $derived((c?.courbe ?? []).map(([j, v]) => [jourDe(instant(j)), v]));
  const mois = $derived.by(() => { if (!points.length) return []; const x = new Date(points[0][0] * 864e5), out = []; for (let i = 0; i < 60; i++) { const j = jourDe(Date.UTC(x.getUTCFullYear(), x.getUTCMonth() + i, 1)); if (j > points.at(-1)[0]) break; out.push([j, MOIS[(x.getUTCMonth() + i) % 12]]); } return out; });
  const marques = $derived(vrais.map((m) => { const j = jourDe(instant(m.t)), y = points.find((p) => p[0] === j)?.[1]; return y === undefined ? null : { x: j, y, bas: y, haut: y, titre: [[quoi(m), dire(m)], [date(j), '']] }; }).filter(Boolean));
  const quoi = (m) => (!m.montant ? 'Écarté' : m.avec ? `Transfert ${m.montant > 0 ? 'de' : 'à'} ${m.avec}` : m.montant > 0 ? 'Dépôt' : 'Retrait'), cle = (m) => m.id ?? m.t;
  const dire = (m) => `${m.exact ? '' : 'environ '}${euros(m.montant, true, Number.isInteger(m.montant) ? 0 : 2)}`;
  function ouvrir(m) { note = null; ouvert = ouvert === cle(m) ? null : cle(m); montant = m.montant ? String(Math.abs(m.montant)).replace('.', ',') : ''; erreur = ''; }
  async function tenter(p) { if (occupe) return; occupe = true; try { c = await p(); ouvert = null; note = null; erreur = ''; } catch (x) { erreur = x.message; } finally { occupe = false; } }
  const corriger = (m, v) => tenter(() => api.corrigerMouvement(m.t, v)), lu = (x) => { const v = Number(String(x).replace(/[\s€]/g, '').replace(',', '.')); if (v > 0) return v; erreur = 'Écris un montant, par exemple 500.'; return null; };
  function enregistrer(e, m) { e.preventDefault(); const v = lu(montant); if (v) corriger(m, m.sens * v); }
  // Un transfert se note une fois, par l'un des deux : l'autre le voit aussi.
  const neuf = (m) => { erreur = ''; ouvert = null; const qui = c.autres[0]?.compte; note = { quoi: qui === undefined ? 'depot' : `${m && m.montant < 0 ? 'envoye' : 'recu'} ${qui}`, montant: m ? String(Math.abs(m.montant)).replace('.', ',') : '', jour: (m ? m.t : new Date(etat.maintenant).toISOString()).slice(0, 10) }; };
  function noter(e) { e.preventDefault(); const v = lu(note.montant); if (!v) return; const [q, avec] = note.quoi.split(' '); tenter(() => api.noterUnMouvement({ quoi: q, montant: v, jour: note.jour, avec: avec ? Number(avec) : null })); }
</script>

{#if c}<Bilan {c} change={(r) => (c = r)} />{/if}
<div class="ct caisse"><header><h2><Emo de="Dépôts et retraits" />Dépôts et retraits</h2>{#if c && !etat.unites && !note}<button type="button" class="bt" onclick={() => neuf(null)}>Noter un mouvement</button>{/if}</header>
  {#if erreur}<p class="dit r" role="alert">{erreur}</p>{/if}
  {#if note && !etat.unites}<form class="note" onsubmit={noter}>
    <p><label for="n-quoi">Quoi</label><select id="n-quoi" class="champ" bind:value={note.quoi}>{#each c.autres as a (a.compte)}<option value="recu {a.compte}">{a.nom} m’a envoyé</option><option value="envoye {a.compte}">J’ai envoyé à {a.nom}</option>{/each}<option value="depot">J’ai déposé</option><option value="retrait">J’ai retiré</option></select></p>
    <p><label for="n-montant">Montant en euros</label><input id="n-montant" class="champ" required inputmode="decimal" autocomplete="off" maxlength="12" bind:value={note.montant} /></p>
    <p><label for="n-jour">Le</label><input id="n-jour" class="champ" type="date" required bind:value={note.jour} /></p>
    <div><button type="submit" class="bt" disabled={occupe}>Enregistrer</button><button type="button" class="bt" onclick={() => { note = null; erreur = ''; }}>Annuler</button></div>
  </form>{/if}
  {#if etat.unites}<p class="dit">Ces montants sont en euros : repasse en euros dans les réglages pour les voir.</p>
  {:else if c && !c.depuis && !c.mouvements.length}<p class="dit">Le relevé du solde vient de commencer. Reviens dans un jour ou deux.</p>
  {:else if c}
    <p class="totaux tab"><span>Déposé <b>{euros(c.depose)}</b></span><span>Retiré <b>{euros(c.retire)}</b></span>{#if vrais.some((m) => m.avec)}<span>Transferts <b>{euros(c.transferts, true)}</b></span>{/if}{#if c.solde !== null}<span>Solde <b>{euros(c.solde)}</b></span>{/if}</p>
    {#if points.length > 1}<div class="gr"><Graphe nom="Solde au plus haut de chaque jour" hauteur={230} ecrireY={(v) => euros(v)} series={[{ nom: 'Solde', points, couleur: 'var(--bleu)', large: 2 }]} points={marques} reperesX={mois} lire={(x) => { const p = points.reduce((a, b) => (Math.abs(b[0] - x) < Math.abs(a[0] - x) ? b : a)); return { x: p[0], texte: `${date(p[0])} : ${euros(p[1])}` }; }} /></div>{/if}
    {#if (tous ? L : vrais).length}<ul>{#each tous ? L : vrais as m (cle(m))}<li>
      <p><span>{quoi(m)}<small>{date(jourDe(instant(m.t)), true)}{m.id === null ? `, ${heure(instant(m.t))}` : ', noté'}</small></span><b class="tab">{m.montant ? dire(m) : ''}</b><button type="button" class="bt" aria-expanded={ouvert === cle(m)} onclick={() => ouvrir(m)}>Corriger</button></p>
      {#if ouvert === cle(m) && m.id !== null}<div class="choix2"><button type="button" class="bt" disabled={occupe} onclick={() => tenter(() => api.retirerUnMouvement(m.id))}>Supprimer{m.avec ? `, chez ${m.avec} aussi` : ''}</button></div>
      {:else if ouvert === cle(m)}<form onsubmit={(e) => enregistrer(e, m)}><label class="cache" for="montant">Montant en euros</label><input id="montant" inputmode="decimal" autocomplete="off" maxlength="12" placeholder="Montant en euros" bind:value={montant} /><button type="submit" class="bt" disabled={occupe}>Enregistrer</button>{#if m.montant}<button type="button" class="bt" disabled={occupe} onclick={() => corriger(m, 0)}>Ce n’en est pas un</button>{/if}{#if m.avec}<button type="button" class="bt" disabled={occupe} onclick={() => tenter(() => api.separer(m.t))}>Pas un transfert</button>{:else if m.montant && c.autres.length}<button type="button" class="bt" onclick={() => neuf(m)}>C’est un transfert</button>{/if}{#if m.corrige}<button type="button" class="bt" disabled={occupe} onclick={() => corriger(m, null)}>Annuler ma correction</button>{/if}</form>{/if}
    </li>{/each}</ul>{:else}<p class="dit">Aucun mouvement repéré.</p>{/if}
    {#if ecartes}<button type="button" class="bt voir" onclick={() => (tous = !tous)}>{tous ? 'Cacher les écartés' : `Voir les écartés (${ecartes})`}</button>{/if}
    <p class="dit">{#if c.depuis}Repérés d’après le solde depuis le {date(jourDe(instant(c.depuis)), true)}, en une demi-journée au moins.{/if} Sous 500{NBSP}€, certains peuvent lui échapper.</p>
  {/if}
</div>

<style>
  .totaux { display: flex; flex-wrap: wrap; gap: 6px 28px; padding: 0 var(--bord) 14px; color: var(--e2); } .totaux b { color: var(--encre); margin-left: 5px; } .gr { padding: 0 16px 12px 10px; } .dit { color: var(--e2); padding: 0 var(--bord) 20px; } .r { color: var(--rouge); }
  ul { padding: 0 var(--bord) 12px; } li + li { border-top: 1px solid var(--voile1); } li p { display: flex; align-items: center; gap: 16px; min-height: 62px; } li span { flex: 1; } li b { white-space: nowrap; } small { display: block; color: var(--e2); }
  .note { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 14px; padding: 4px var(--bord) 22px; align-items: end; } .note .champ { width: 100%; min-width: 0; color-scheme: dark; } .note div { grid-column: 1 / -1; display: flex; gap: 10px; } .choix2 { padding-bottom: 16px; }
  li form { display: flex; flex-wrap: wrap; gap: 10px; padding: 0 0 16px; } li input { border: 0; flex: 1 1 150px; min-width: 0; height: 44px; padding: 0 16px; border-radius: 14px; background: var(--leve); } .voir { margin: 0 var(--bord) 16px; }
</style>
