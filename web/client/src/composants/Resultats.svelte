<script>
  import Lien from './Lien.svelte';
  import { argent, cote, quand } from '../lib/format.js';
  let { matchs, unites, maintenant } = $props();
</script>

<ul>
  {#each matchs as m (m.id)}
    <li data-circuit={m.circuit}>
      <div class="score" style:--sets={Math.max(m.sets.length, 1)}>
        {#each m.camps as nom, k}
          <span class={['nom', { notre: nom === m.joueur }]}>{#if nom === m.joueur}<span class="cache">notre joueur : </span>{/if}<Lien vers={m.lien}>{nom}</Lien></span>
          {#each m.sets as s}<b class={[{ pris: s[k] > s[1 - k], notre: nom === m.joueur }]}>{s[k]}</b>{:else}<span class="texte">{k === 0 ? m.score : ''}</span>{/each}
        {/each}
      </div>
      <div class="gagne"><span class="chiffre {m.gain >= 0 ? 'gain' : 'perte'}">{argent(m.gain, unites, true)}</span><span>{m.circuit}, {quand(m.quand, maintenant).split(' ').slice(0, -1).join(' ') || 'aujourd’hui'}</span></div>
    </li>
  {/each}
</ul>

<style>
  ul { display: grid; gap: 6px; margin-top: 10px; }
  li { position: relative; display: grid; grid-template-columns: minmax(0, 1fr) 6.6rem; align-items: center; gap: 14px; padding: 11px 0 11px 18px; }
  /* Le circuit : une barre ronde, le long des deux noms. */
  li::before { content: ''; position: absolute; left: 0; top: 13px; bottom: 13px; width: 6px; border-radius: 99px; background: var(--plein); }
  .score { display: grid; grid-template-columns: minmax(0, 1fr) repeat(var(--sets), 27px); gap: 4px; align-items: center; }
  .nom { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--encre2); }
  .nom.notre { color: var(--encre); font-weight: 700; }
  b { height: 27px; display: grid; place-items: center; font-weight: 600; line-height: 1; color: var(--encre3); border-radius: 9px; font-variant-numeric: tabular-nums; }
  b.pris { color: var(--encre); font-weight: 800; background: var(--creux); }
  .texte { color: var(--encre2); font-size: 0.9rem; }
  .gagne { text-align: right; } .gagne .chiffre { display: block; font-size: 1.42rem; }
  .gagne span:last-child { color: var(--encre2); font-size: 0.92rem; white-space: nowrap; }
</style>
