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
  ul { margin-top: 8px; }
  li { display: grid; grid-template-columns: minmax(0, 1fr) 6.6rem; align-items: center; gap: 14px; padding: 12px 0 12px 16px; background: linear-gradient(var(--plein), var(--plein)) left / 2px calc(100% - 30px) no-repeat; }
  .score { display: grid; grid-template-columns: minmax(0, 1fr) repeat(var(--sets), 22px); gap: 3px 4px; align-items: center; }
  .nom { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--encre2); }
  .nom.notre { color: var(--encre); font-weight: 500; }
  b { text-align: center; font-weight: 400; color: var(--encre3); font-variant-numeric: tabular-nums; }
  b.pris { color: var(--encre); font-weight: 500; }
  .texte { color: var(--encre2); font-size: 0.9rem; }
  .gagne { text-align: right; } .gagne .chiffre { display: block; font-size: 1.25rem; }
  .gagne span:last-child { color: var(--encre2); font-size: 0.92rem; white-space: nowrap; }
</style>
