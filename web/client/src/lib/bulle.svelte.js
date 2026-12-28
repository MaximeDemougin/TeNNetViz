// La bulle qui suit la souris : ce qu'on n'ecrit pas a l'ecran, elle le dit.
// Au doigt, elle vient a l'appui long, et reste jusqu'au toucher suivant.
import { Spring } from 'svelte/motion';
import { coup } from './gestes.svelte.js';
import { calme } from './mouvement.js';
class Bulle { dit = $state.raw(null); ou = $state.raw(null); pos = new Spring({ x: 0, y: 0 }, { stiffness: 0.24, damping: 0.78 }); }
export const bulle = new Bulle();
let porteur = null, defaire = null;
/** `ou` : 'gauche', hors de l'element, a sa gauche ; 'dessus', au-dessus de la ligne. Elle ne cache jamais ce qu'on vise. */
export function montrer(qui, dit, e, ou = '') {
  const neuf = porteur !== qui && !bulle.dit;
  const r = ou ? qui.getBoundingClientRect() : null;
  porteur = qui; bulle.dit = dit; bulle.ou = r && { ou, x: r.left, y: r.top, bas: r.bottom };
  bulle.pos.set({ x: e.clientX, y: e.clientY }, { instant: neuf || calme });
}
export function cacher(qui) { if (porteur === qui) { porteur = null; bulle.dit = null; } }
/** Au doigt : on touche ailleurs, ou la page defile, et elle s'en va. */
export function fermer() { const f = defaire; porteur = defaire = null; bulle.dit = null; f?.(); }
/** {@attach survol(() => ({ titre, lignes: [[nom, valeur, ton]] }), entrer, sortir)} */
export const survol = (f, entrer = null, sortir = null, ou = '') => (el) => {
  const va = (e) => { if (e.pointerType !== 'mouse') return; const d = f?.(); if (d) montrer(el, d, e, ou); else cacher(el); }, ici = (e) => { va(e); if (e.pointerType === 'mouse') entrer?.(); }, part = (e) => { if (e?.pointerType === 'touch') return; cacher(el); sortir?.(); };
  const clic = () => cacher(el);
  // L'appui long. Bouger de quelques pixels, c'est defiler : on laisse.
  let t = 0, long = false, x = 0, y = 0;
  const poser = (e) => { if (e.pointerType !== 'touch') return; long = false; x = e.clientX; y = e.clientY; clearTimeout(t); t = setTimeout(() => { const d = f?.(); if (!d) return; long = true; coup(14); entrer?.(); montrer(el, d, { clientX: x, clientY: y }, 'dessus'); defaire = sortir; }, 420); };
  const bouger = (e) => { if (Math.hypot(e.clientX - x, e.clientY - y) > 8) clearTimeout(t); }, lever = () => clearTimeout(t);
  const retenir = (e) => { if (!long) return; long = false; e.preventDefault(); e.stopImmediatePropagation(); }, menu = (e) => { if (long || e.pointerType === 'touch') e.preventDefault(); };
  const E = [['click', retenir, true], ['pointerdown', poser], ['pointermove', bouger], ['pointerup', lever], ['pointercancel', lever], ['contextmenu', menu]]; for (const [n, h, c] of E) el.addEventListener(n, h, c);
  el.addEventListener('click', clic); el.addEventListener('pointerenter', ici); el.addEventListener('pointermove', va); el.addEventListener('pointerleave', part);
  return () => { clearTimeout(t); for (const [n, h, c] of E) el.removeEventListener(n, h, c); el.removeEventListener('click', clic); el.removeEventListener('pointerenter', ici); el.removeEventListener('pointermove', va); el.removeEventListener('pointerleave', part); if (porteur === el) part(); };
};
