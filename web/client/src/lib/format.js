// Ecrire les nombres et les dates. Rien d'autre.
export const NBSP = '\u00a0', JOUR = 864e5;
const F = new Map();
const ecrire = (v, d) => {
  if (!F.has(d)) F.set(d, new Intl.NumberFormat('fr-FR', { minimumFractionDigits: d, maximumFractionDigits: d }));
  return F.get(d).format(Math.abs(v));
};
const absent = (v) => v === null || v === undefined || Number.isNaN(v);
export function nombre(v, d = 0, signe = false) {
  if (absent(v)) return '—';
  const n = ecrire(v, d), nul = !/[1-9]/.test(n);
  return (nul ? '' : v < 0 ? '−' : signe ? '+' : '') + n;
}
export const pourcent = (v, d = 1, signe = true) => (absent(v) ? '—' : nombre(v, d, signe) + NBSP + '%');
export const cote = (v) => (v ? v.toFixed(2) : '—');
export const pluriel = (n, un, des = un + 's') => `${nombre(n)} ${Math.abs(n) > 1 ? des : un}`;
export const ton = (v) => (absent(v) || Math.abs(v) < 1e-9 ? '' : v > 0 ? 'v' : 'r');

// Les instants du serveur sont a l'heure de Paris, sans fuseau : on les lit en
// UTC et on n'y touche plus, sinon un visiteur a Montreal verrait d'autres heures.
export const instant = (iso) => (iso ? Date.parse(iso.length === 10 ? `${iso}T00:00Z` : `${iso}Z`) : NaN);
export const jourDe = (t) => Math.floor(t / JOUR);
export const MOIS = ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.'];
export const MOIS_LONGS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre'];
export const JOURS = ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche'];
export const date = (jour, annee = false) => { const x = new Date(jour * JOUR); return `${x.getUTCDate()} ${MOIS[x.getUTCMonth()]}${annee ? ` ${x.getUTCFullYear()}` : ''}`; };
export const heure = (t) => (Number.isNaN(t) ? '—' : new Date(t).toISOString().slice(11, 16));
export function quand(t, maintenant) {
  if (Number.isNaN(t)) return 'heure inconnue';
  const e = jourDe(t) - jourDe(maintenant);
  return e === 0 ? heure(t) : e === 1 ? `demain ${heure(t)}` : e === -1 ? `hier ${heure(t)}` : `${date(jourDe(t))} ${heure(t)}`;
}
export function dans(ms) {
  const m = Math.max(0, Math.round(ms / 6e4)), h = Math.floor(m / 60);
  return h ? `dans ${h}${NBSP}h${NBSP}${String(m % 60).padStart(2, '0')}` : m ? `dans ${m}${NBSP}min` : 'maintenant';
}
/** Finir une phrase, meme sur « 13 nov. ». */
export const finir = (s) => (s.endsWith('.') ? s : `${s}.`);
/** Une cle par ligne, meme si deux lignes sont identiques : un pari place en
    deux fois ne doit pas figer la page. */
export function uniques(l, f) { const n = new Map(); return l.map((o) => { const k = f(o), i = n.get(k) ?? 0; n.set(k, i + 1); return { ...o, cle: i ? `${k} ${i}` : `${k}` }; }); }
export const borner = (v, a, b) => Math.max(a, Math.min(b, v));
