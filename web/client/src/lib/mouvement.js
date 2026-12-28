// Les gestes communs : rien ne saute, tout se deplace.
import { cubicOut } from 'svelte/easing';
export const calme = matchMedia('(prefers-reduced-motion: reduce)').matches;
/** S'ouvrir a sa taille. */
export function ouvrir(el) {
  const h = el.offsetHeight;
  return { duration: calme ? 0 : Math.min(520, 260 + h / 4), easing: cubicOut, css: (t) => `overflow:hidden;height:${t * h}px;opacity:${Math.min(1, t * 1.4)}` };
}
