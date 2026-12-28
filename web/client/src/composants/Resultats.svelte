<script>
  import Lien from './Lien.svelte';
  import { argent, cote, quand } from '../lib/format.js';
  let { matchs, unites, maintenant } = $props();
</script>

<ul>
  {#each matchs as m (m.id)}
    <li>
      <div class="score" style:--sets={Math.max(m.sets.length, 1)}>
        {#each m.camps as nom, k}
          <span class={['nom', { notre: nom === m.joueur }]}>{#if nom === m.joueur}<span class="cache">notre joueur : </span>{/if}<Lien vers={m.lien}>{nom}</Lien></span>
          {#each m.sets as s}<b class={[{ pris: s[k] > s[1 - k], notre: nom === m.joueur }]}>{s[k]}</b>{:else}<span class="texte">{k === 0 ? m.score : ''}</span>{/each}
        {/each}
      </div>
      <div class="gagne"><span class="chiffre {m.gain >= 0 ? 'gain' : 'perte'}">{argent(m.gain, unites, true)}</span><span>à {cote(m.cote)}, {quand(m.quand, maintenant).split(' ').slice(0, -1).join(' ') || 'aujourd’hui'}</span></div>
    </li>
  {/each}
</ul>

<style>
  li { display: grid; grid-template-columns: minmax(0, 1fr) 7.2rem; align-items: center; gap: 18px; padding: 11px 0; border-top: 1px solid var(--trait); }
  .score { display: grid; grid-template-columns: minmax(0, 1fr) repeat(var(--sets), 30px); gap: 3px; align-items: center; }
  .nom { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--encre2); }
  .nom.notre { color: var(--encre); font-weight: 700; }
  b { height: 26px; display: grid; place-items: center; font: 500 1.3rem/1 var(--affiche); color: var(--encre3); }
  b.pris { color: var(--encre); font-weight: 900; }
  .texte { color: var(--encre2); font-size: 0.9rem; }
  .gagne { text-align: right; } .gagne .chiffre { display: block; font-size: 1.9rem; }
  .gagne span:last-child { color: var(--encre2); font-size: 0.92rem; white-space: nowrap; }
  @media (max-width: 720px) { li { grid-template-columns: minmax(0, 1fr) 5.6rem; gap: 10px; } .score { grid-template-columns: minmax(0, 1fr) repeat(var(--sets), 26px); } .gagne .chiffre { font-size: 1.7rem; } }
</style>
