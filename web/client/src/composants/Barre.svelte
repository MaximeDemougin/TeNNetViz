<script>
  import Bascule from './Bascule.svelte';
  import Marque from './Marque.svelte';
  let { vue, demo, theme, changer, changerTheme, sortir } = $props();
  let etroit = $state(false);
  $effect(() => { const m = matchMedia('(max-width: 720px)'), f = () => (etroit = m.matches); f(); m.addEventListener('change', f); return () => m.removeEventListener('change', f); });
  // Une seule page pour l'instant : le logo ramene en haut, sans tout recharger.
  const remonter = (e) => { e.preventDefault(); scrollTo({ top: 0, behavior: 'smooth' }); };
  const AUTRES = ['Paris', 'Performance', 'Direct', 'Système'];
</script>

<div class="barre">
  <a class="marque" href="/" onclick={remonter} aria-label="TeNNet, accueil"><Marque taille={46} /><span>TeNNet</span></a>
  <nav aria-label="Pages">
    <a href="/" aria-current="page" onclick={remonter}>Aujourd'hui</a>
    {#each AUTRES as nom (nom)}<span class="plus-tard" title="Pas encore construite">{nom}</span>{/each}
  </nav>
  <div class="reglages">
    {#if demo}<span class="demo">Données fictives</span>{/if}
    {#if vue?.saisons.length > 1}
      <label class="saison"><span class="cache">Saison</span><select value={vue.saison} onchange={(e) => changer({ saison: e.currentTarget.value })}>{#each vue.saisons as s (s)}<option value={s}>{etroit ? s : `Saison ${s}`}</option>{/each}</select></label>
    {/if}
    {#if vue}<Bascule allume={vue.unites} changer={(v) => changer({ unites: v })}>{etroit ? 'Sans €' : 'Sans euros'}</Bascule>{/if}
    <button type="button" class="rond" aria-label={theme === 'jour' ? 'Passer en sombre' : 'Passer en clair'} onclick={changerTheme}>
      <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><circle cx="12" cy="12" r="8.500" fill="none" stroke="currentColor" stroke-width="2.500" /><path d="M12 3.500a8.500 8.500 0 0 1 0 17Z" fill="currentColor" /></svg>
    </button>
    <button type="button" class="sortir" onclick={sortir}>Sortir</button>
  </div>
</div>

<style>
  .barre { position: sticky; top: 0; z-index: 20; display: flex; align-items: center; gap: 34px; padding: 0 36px; min-height: 74px; background: var(--fond); border-bottom: 1px solid var(--trait); }
  .marque { display: flex; align-items: center; gap: 10px; text-decoration: none; font: 900 2rem/1 var(--affiche); }
  nav { display: flex; gap: 4px; align-items: center; }
  nav a, .plus-tard { padding: 9px 20px 9px 14px; font-weight: 600; text-decoration: none; white-space: nowrap; }
  nav a { background: var(--creux); border-radius: var(--demi); } .plus-tard { color: var(--encre3); cursor: default; }
  .reglages { margin-left: auto; display: flex; align-items: center; gap: 20px; }
  .demo { font-weight: 600; color: var(--alerte); white-space: nowrap; }
  select { appearance: none; border: 0; border-radius: var(--demi); min-height: 42px; padding: 0 42px 0 14px; font-weight: 600; cursor: pointer;
    background: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='8'%3E%3Cpath d='m1 1 5 5 5-5' fill='none' stroke='%2387a89f' stroke-width='2.500'/%3E%3C/svg%3E") right 17px center no-repeat var(--creux); }
  option { background: var(--plan); color: var(--encre); }
  .rond { width: 44px; height: 44px; display: grid; place-items: center; border: 0; background: none; border-radius: 50%; color: var(--encre2); } .rond:hover, .sortir:hover { color: var(--encre); }
  .sortir { border: 0; background: none; padding: 0; min-height: 44px; color: var(--encre2); font-weight: 600; }
  @media (max-width: 1180px) { .barre { flex-wrap: wrap; gap: 0 20px; padding: 8px 16px; } nav { order: 3; width: 100%; overflow-x: auto; scrollbar-width: none; margin: 0 -6px; } .reglages { gap: 12px; } }
  @media (max-width: 720px) { .barre { flex-wrap: wrap; gap: 0 8px; } .marque span, .demo { display: none; } .reglages { gap: 10px; } select { padding: 0 32px 0 10px; background-position: right 12px center; } nav a, .plus-tard { padding: 8px 12px 8px 9px; font-size: 0.95rem; } nav { justify-content: space-between; gap: 0; } nav .plus-tard { padding: 8px 5px; } }
</style>
