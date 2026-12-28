// La bulle qui suit la souris : ce qu'on n'ecrit pas a l'ecran, elle le dit.
// Au doigt elle ne parait pas : tout ce qu'elle dit se lit aussi en touchant.
import { Spring } from 'svelte/motion';
import { calme } from './mouvement.js';
class Bulle { dit = $state.raw(null); ou = $state.raw(null); pos = new Spring({ x: 0, y: 0 }, { stiffness: 0.24, damping: 0.78 }); }
export const bulle = new Bulle();
let porteur = null;
/** `ou` : 'gauche', hors de l'element, a sa gauche ; 'dessus', au-dessus de la ligne. Elle ne cache jamais ce qu'on vise. */
export function montrer(qui, dit, e, ou = '') {
  const neuf = porteur !== qui && !bulle.dit;
  const r = ou ? qui.getBoundingClientRect() : null;
  porteur = qui; bulle.dit = dit; bulle.ou = r && { ou, x: r.left, y: r.top, bas: r.bottom };
  bulle.pos.set({ x: e.clientX, y: e.clientY }, { instant: neuf || calme });
}
export function cacher(qui) { if (porteur === qui) { porteur = null; bulle.dit = null; } }
/** {@attach survol(() => ({ titre, lignes: [[nom, valeur, ton]] }), entrer, sortir)} */
export const survol = (f, entrer = null, sortir = null, ou = '') => (el) => {
  const va = (e) => { if (e.pointerType !== 'mouse') return; const d = f?.(); if (d) montrer(el, d, e, ou); else cacher(el); }, ici = (e) => { va(e); if (e.pointerType === 'mouse') entrer?.(); }, part = () => { cacher(el); sortir?.(); };
  const clic = () => cacher(el);
  el.addEventListener('click', clic); el.addEventListener('pointerenter', ici); el.addEventListener('pointermove', va); el.addEventListener('pointerleave', part);
  return () => { el.removeEventListener('click', clic); el.removeEventListener('pointerenter', ici); el.removeEventListener('pointermove', va); el.removeEventListener('pointerleave', part); if (porteur === el) part(); };
};
/** Une lumiere douce sous la souris, dans une carte. */
export const lueur = (el) => {
  const va = (e) => { const r = el.getBoundingClientRect(); el.style.setProperty('--mx', `${e.clientX - r.left}px`); el.style.setProperty('--my', `${e.clientY - r.top}px`); };
  el.addEventListener('pointermove', va); return () => el.removeEventListener('pointermove', va);
};
