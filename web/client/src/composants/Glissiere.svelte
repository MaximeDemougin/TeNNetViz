<script>
  // Entre deux valeurs : on glisse, ou on tape le chiffre exact. Au bout de la
  // piste, il n'y a plus de limite de ce cote-la.
  let { nom, crans, valeur = null, ecrire = String, unite = '', essayer = () => {}, changer } = $props();
  const fin = $derived(crans.length - 1), a = $derived(valeur?.[0] ?? null), b = $derived(valeur?.[1] ?? null);
  /** Le cran le plus proche : une valeur tapee a la main tombe entre deux. */
  const rang = (v) => crans.reduce((m, c, i) => (Math.abs(c - v) < Math.abs(crans[m] - v) ? i : m), 0);
  let i = $derived(a === null ? 0 : rang(a)), j = $derived(b === null ? fin : rang(b)), tenu = $state(false);
  const borne = () => [i <= 0 ? null : tenu !== 'j' ? crans[i] : a, j >= fin ? null : tenu !== 'i' ? crans[j] : b];
  function glisser(qui, e) { const v = +e.currentTarget.value; tenu = qui; if (qui === 'i') i = Math.min(v, j - 1); else j = Math.max(v, i + 1); e.currentTarget.value = qui === 'i' ? i : j; essayer(borne()); }
  function lacher() { if (!tenu) return; const v = borne(); tenu = false; changer(v); }
  function taper(qui, e) { const t = e.currentTarget.value.replace(',', '.').replace(/[^\d.-]/g, ''), v = t === '' ? null : +t; if (v !== null && Number.isNaN(v)) { e.currentTarget.value = texte(qui); return; } let c = qui === 'i' ? [v, b] : [a, v]; if (c[0] !== null && c[1] !== null && c[0] > c[1]) c = [c[1], c[0]]; changer(c); }
  const texte = (qui) => { const v = tenu ? borne()[qui === 'i' ? 0 : 1] : qui === 'i' ? a : b; return v === null ? '' : ecrire(v); };
</script>

<div class="g"><input class="n tab" inputmode="decimal" aria-label="{nom}, au moins" placeholder={ecrire(crans[0])} value={texte('i')} onchange={(e) => taper('i', e)} />
  <div class="piste" style:--a="{(i / fin) * 100}%" style:--b="{(j / fin) * 100}%"><i></i><input type="range" min="0" max={fin} value={i} aria-label="{nom}, au moins" aria-valuetext={i <= 0 ? 'sans limite' : ecrire(crans[i]) + unite} oninput={(e) => glisser('i', e)} onchange={lacher} /><input type="range" min="0" max={fin} value={j} aria-label="{nom}, au plus" aria-valuetext={j >= fin ? 'sans limite' : ecrire(crans[j]) + unite} oninput={(e) => glisser('j', e)} onchange={lacher} /></div>
  <input class="n tab" inputmode="decimal" aria-label="{nom}, au plus" placeholder={ecrire(crans[fin])} value={texte('j')} onchange={(e) => taper('j', e)} /></div>

<style>
  .g { display: grid; grid-template-columns: 74px minmax(0, 1fr) 74px; gap: 16px; align-items: center; } .n { width: 100%; height: 40px; border: 0; border-radius: 12px; background: var(--leve2); text-align: center; font-weight: 600; transition: background 0.2s; } .n:focus { outline: 0; background: var(--leve3); } .n::placeholder { color: var(--e3); font-weight: 400; }
  .piste { position: relative; height: 40px; margin: 0 4px; } .piste::before, i { content: ''; position: absolute; top: 18px; height: 5px; border-radius: 5px; } .piste::before { inset-inline: 0; background: var(--leve3); } i { left: var(--a); width: calc(var(--b) - var(--a)); background: var(--vert); }
  [type='range'] { position: absolute; inset: 0; width: calc(100% + 24px); height: 40px; margin: 0 -12px; appearance: none; background: none; pointer-events: none; outline: 0; } [type='range']::-webkit-slider-thumb { appearance: none; pointer-events: auto; width: 24px; height: 24px; border-radius: 50%; background: #fff; border: 0; cursor: grab; box-shadow: 0 2px 8px rgb(0 0 0 / 0.45); transition: scale 0.2s var(--souple); } [type='range']::-moz-range-thumb { pointer-events: auto; width: 24px; height: 24px; border-radius: 50%; background: #fff; border: 0; cursor: grab; } [type='range']::-webkit-slider-thumb:hover { scale: 1.15; } [type='range']:active::-webkit-slider-thumb { cursor: grabbing; scale: 1.2; } [type='range']:focus-visible::-webkit-slider-thumb { box-shadow: 0 0 0 3px var(--vert); }
  @media (max-width: 900px) { .g { grid-template-columns: 64px minmax(0, 1fr) 64px; gap: 14px; } .n { height: 44px; } }
</style>
