<script>
  import Emo from './Emo.svelte';
  // La carte d'un pari, celle du site d'origine : qui joue, puis toujours les
  // memes lignes au meme endroit, et ce qui compte dans le cadre du bas.
  // lignes, pied : [nom, valeur, couleur]. sets : le score, s'il se joue.
  let { circuit, tournoi, quand, vif = false, noms, sets = null, lignes, pied, marque = '', point = true, fort = false, nom, ouvrir } = $props();
</script>

<article class={['billet', circuit, { vif }]}>
  <header>{#if point}<Emo de={circuit} />{/if}<span class="ou">{tournoi}</span>{#if marque}<em>{marque}</em>{/if}<span class="h">{quand}</span></header>
  <div class="qui"><h3><button type="button" onclick={ouvrir} aria-label={nom}><span class="moi">{noms[0]}</span><span>{noms[1]}</span></button></h3>
    {#if sets}<span class="sets2 tab">{#each sets.joueurs as j, i (i)}<span>{#each j.jeux as n, z (z)}<b class={{ w: z === j.jeux.length - 1 || +n > +sets.joueurs[1 - i].jeux[z] }}>{n}</b>{/each}<b class="pt">{j.point}</b></span>{/each}</span>{/if}</div>
  <dl class="tab">{#each lignes as [n, v, t] (n)}<div><dt><Emo de={n} />{n}</dt><dd class={t}>{v}{#if fort && n === 'Marge'}<Emo de="forte" apres />{/if}</dd></div>{/each}</dl>
  <div class="pieds tab">{#each pied as [n, v, t] (n)}<p class="pied {t}"><span><Emo de={n} />{n}</span><b>{v}{#if fort && n === 'Marge'}<Emo de="forte" apres />{/if}</b></p>{/each}</div>
</article>

<style>
  .billet { position: relative; overflow: hidden; display: flex; flex-direction: column; background: var(--carte); border-radius: 20px; padding: 20px 22px 20px; box-shadow: inset 0 0 0 1px rgb(255 255 255 / 0.05); transition: translate 0.45s var(--souple), box-shadow 0.3s, background 0.3s; }
  /* Le reflet qui passe au survol : il vient de tes cartes. */
  .billet::before { content: ''; position: absolute; inset: 0; translate: -100%; background: linear-gradient(100deg, transparent 20%, rgb(255 255 255 / 0.07) 50%, transparent 80%); pointer-events: none; } .billet:has(:focus-visible) { box-shadow: 0 0 0 2px var(--vert); }
  header { display: flex; align-items: center; gap: 10px; color: var(--e2); white-space: nowrap; } .ou { overflow: hidden; text-overflow: ellipsis; margin-right: auto; } em { font-style: normal; color: var(--ambre); } .h { color: var(--encre); font-weight: 500; } .vif .h { color: #ff8785; }
  .qui { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 14px 0 16px; margin-bottom: 12px; border-bottom: 1px solid rgb(255 255 255 / 0.08); } h3 { font-size: 19px; line-height: 1.4; letter-spacing: -0.01em; } button { display: grid; outline: 0; width: 100%; } button::after { content: ''; position: absolute; inset: 0; } button span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-weight: 400; color: var(--e2); } button .moi { font-weight: 600; color: var(--encre); } .sets2 { font-size: 18px; gap: 3px; flex: none; }
  dl { display: grid; gap: 1px; margin-bottom: 16px; } dl div { display: flex; justify-content: space-between; gap: 14px; min-height: 31px; align-items: center; white-space: nowrap; } dt { color: var(--e2); } dd { font-weight: 600; overflow: hidden; text-overflow: ellipsis; }
  .pieds { margin-top: auto; display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); gap: 8px; } .pied { display: grid; justify-items: center; gap: 1px; padding: 11px 8px 12px; border-radius: 13px; white-space: nowrap; background: color-mix(in srgb, currentColor 12%, transparent); transition: background 0.25s; } .pied span { color: var(--e2); font-size: 15px; } .pied b { font-size: 24px; font-weight: 700; letter-spacing: -0.02em; line-height: 1.25; } .pied:not(.v, .r, .violet) { color: var(--e2); background: rgb(255 255 255 / 0.04); } .violet { color: var(--violet); }
  @media (hover: hover) { .billet:hover { translate: 0 -4px; background: #1f2633; box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--c) 45%, transparent), 0 18px 40px rgb(0 0 0 / 0.35); } .billet:hover::before { translate: 100%; transition: translate 0.75s ease-out; } .billet:hover .pied { background: color-mix(in srgb, currentColor 20%, transparent); } }
  @media (max-width: 900px) { .billet { padding: 18px 18px; } dl div { min-height: 29px; } }
</style>
