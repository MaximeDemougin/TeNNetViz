<script>
  // Le pari montre a cote de la courbe : celui qu'on survole, celui qu'on a
  // choisi, sinon le dernier regle.
  import { argent, etat, precis } from '../lib/etat.svelte.js';
  import { borner, cote, date, heure, nombre } from '../lib/format.js';
  let { pari, cumul } = $props();
</script>

<article class="{pari.circuit} {pari.gain > 0 ? 'gagne' : pari.gain < 0 ? 'perdu' : ''}">
  <h3>{pari.match}</h3>
  <p class="ou"><span class="c">{pari.circuit}</span>, {[pari.niveau, pari.surface, pari.tour].filter(Boolean).join(', ')}</p>
  <div class="deux">
    <dl>
      <div><dt>Date</dt><dd>{date(pari.jour)}, {heure(pari.t)}</dd></div><div><dt>Joueur</dt><dd>{pari.joueur}</dd></div>
      <div><dt>Mise</dt><dd class="a">{precis(pari.mise, false)}</dd></div><div><dt>Cote</dt><dd>{cote(pari.cote)} pour {cote(pari.juste)}</dd></div><div><dt>Score</dt><dd>{pari.score || '—'}</dd></div>
    </dl>
    <p class="rond"><span>Résultat</span><b>{precis(pari.gain)}</b><span>{pari.gain > 0 ? 'Gagné' : pari.gain < 0 ? 'Perdu' : 'Annulé'}</span></p>
  </div>
  <div class="marge"><p>Marge <b>{nombre(pari.marge, 1, true)} %{pari.marge >= 10 ? ', forte' : ''}</b></p><div><i class={{ fort: pari.marge >= 10 }} style:width="{borner(pari.marge * 10, 2, 100)}%"></i></div></div>
  <p class="pied"><span>Cumul <b>{argent(cumul)}</b></span><span>Attendu <b class="b">{precis(pari.attendu)}</b></span><button type="button" onclick={() => (etat.fiche = pari)}>Fiche complète</button></p>
</article>

<style>
  article { --k: var(--e2); background: linear-gradient(180deg, rgb(18 20 24 / 0.9), rgb(23 25 30 / 0.85)); border-radius: 14px; padding: 18px; border: 1px solid var(--trait); min-height: 420px; display: flex; flex-direction: column; } .gagne { --k: var(--vert); } .perdu { --k: var(--rouge); }
  h3 { font-size: 20px; font-weight: 700; line-height: 1.2; } .ou { color: var(--e2); margin: 5px 0 14px; } .deux { grid-template-columns: minmax(0, 1fr) 122px; gap: 14px; align-items: center; }
  dl { display: grid; gap: 7px; } dl div { background: var(--leve); border-radius: 8px; padding: 6px 10px; display: flex; gap: 7px; } dt { color: var(--e2); } dd { font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .rond { width: 122px; height: 122px; border-radius: 50%; display: grid; place-content: center; text-align: center; background: color-mix(in srgb, var(--k) 13%, transparent); border: 1px solid color-mix(in srgb, var(--k) 34%, transparent); } .rond span { color: var(--e2); font-size: 15px; } .rond b { font-size: 20px; color: var(--k); line-height: 1.25; }
  .marge { margin-top: 18px; } .marge p { display: flex; justify-content: space-between; color: var(--e2); } .marge b { color: var(--encre); } .marge div { height: 9px; border-radius: 9px; background: rgb(255 255 255 / 0.07); margin-top: 6px; overflow: hidden; } i { display: block; height: 100%; border-radius: 9px; background: linear-gradient(90deg, #3b82f6, #60a5fa); } i.fort { background: linear-gradient(90deg, #7c3aed, #c084fc); }
  .pied { margin-top: auto; padding-top: 12px; border-top: 1px solid var(--trait); display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 4px 14px; color: var(--e2); } .pied b:not(.b) { color: var(--encre); } .pied button { color: var(--encre); text-decoration: underline; text-underline-offset: 4px; text-decoration-color: var(--e3); min-height: 32px; }
  @media (max-width: 1420px) and (min-width: 1101px) { .deux { grid-template-columns: minmax(0, 1fr) 102px; gap: 10px; } .rond { width: 102px; height: 102px; } .rond b { font-size: 17px; } dl div { padding: 6px 8px; gap: 5px; } }
  @media (max-width: 900px) { article { min-height: 0; } .marge { margin-bottom: 16px; } .pied button { min-height: 44px; } }
</style>
