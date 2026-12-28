// Les gestes communs : rien ne saute, tout se deplace.
import { cubicOut } from 'svelte/easing';
export const calme = matchMedia('(prefers-reduced-motion: reduce)').matches;
export const SOUPLE = 'cubic-bezier(0.22, 1, 0.36, 1)';
/** Un mot quitte sa place pour en prendre une autre. */
export function voler(el, de) {
  if (!el || calme) return;
  const a = el.getBoundingClientRect();
  if (!a.width) return;
  el.animate([{ transformOrigin: '0 0', transform: `translate(${de.left - a.left}px, ${de.top - a.top}px) scale(${de.height / a.height})` }, { transformOrigin: '0 0', transform: 'none' }], { duration: 620, easing: SOUPLE });
}
/** Se poser, l'un apres l'autre, sans faire attendre. */
export const poser = (_, { i = 0 } = {}) => ({ duration: calme ? 0 : 420, delay: calme ? 0 : Math.min(i, 9) * 28, easing: cubicOut, css: (t, u) => `opacity:${t};transform:translateY(${u * 14}px)` });
/** S'ouvrir a sa taille. */
export function ouvrir(el) {
  const h = el.offsetHeight;
  return { duration: calme ? 0 : Math.min(520, 260 + h / 4), easing: cubicOut, css: (t) => `overflow:hidden;height:${t * h}px;opacity:${Math.min(1, t * 1.4)}` };
}
