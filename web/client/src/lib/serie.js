import { lire } from './format.js';

/** Les journees d'une periode, avec leur cumul reparti de zero. */
export function cumuler(journees, debut = null, fin = null) {
  let c = 0, a = 0;
  const out = [];
  for (const x of journees) {
    if ((debut && x.j < debut) || (fin && x.j > fin)) continue;
    const t = lire(x.j).getTime();
    // La courbe part de ZERO, la veille : sans ce point, elle demarrait deja
    // riche ou pauvre du premier jour.
    if (!out.length) out.push({ j: 'veille', t: t - 864e5, g: 0, a: 0, m: 0, n: 0, v: 0, s: x.s, c: 0, ca: 0, veille: true });
    c += x.g; a += x.a;
    out.push({ ...x, t, c, ca: a });
  }
  return out;
}
export function bilan(points) {
  const s = { gain: 0, attendu: 0, mise: 0, paris: 0, gagnes: 0 };
  for (const p of points) { s.gain += p.g; s.attendu += p.a; s.mise += p.m; s.paris += p.n; s.gagnes += p.v; }
  return { ...s, roi: s.mise > 0 ? (s.gain / s.mise) * 100 : null, taux: s.paris ? (s.gagnes / s.paris) * 100 : null };
}
/** Il y a `n` jours, aujourd'hui compris. */
export const ilYA = (maintenant, n) => new Date(lire(maintenant.slice(0, 10)).getTime() - (n - 1) * 864e5).toISOString().slice(0, 10);
export function graduations(bas, haut, combien = 4) {
  const brut = Math.max((haut - bas) / combien, 1e-9), base = 10 ** Math.floor(Math.log10(brut));
  const pas = [1, 2, 5, 10].map((k) => k * base).find((k) => k >= brut);
  const out = [];
  for (let k = Math.ceil(bas / pas); k <= Math.floor(haut / pas); k++) out.push(+(k * pas).toFixed(6));
  return out;
}
