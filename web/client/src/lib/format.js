// Les nombres a la francaise. Un montant passe TOUJOURS par `argent` : c'est
// la qu'est decide « € » ou « u ».
const NBSP = '\u00a0';
const nus = new Map();
function ecrire(v, d) {
  if (!nus.has(d)) nus.set(d, new Intl.NumberFormat('fr-FR', { minimumFractionDigits: d, maximumFractionDigits: d }));
  return nus.get(d).format(Math.abs(v)).replace(/\u202f/g, NBSP);
}
export function nombre(v, d = 0, signe = false) {
  if (v === null || v === undefined || Number.isNaN(v)) return '—';
  const n = ecrire(v, d), nul = !/[1-9]/.test(n);
  return (nul ? '' : v < 0 ? '\u2212' : signe ? '+' : '') + n;
}
export const argent = (v, unites, signe = false, d = unites ? 1 : 0) =>
  v === null || v === undefined ? '—' : nombre(v, d, signe) + NBSP + (unites ? 'u' : '€');
export const pourcent = (v, d = 1, signe = false) => (v === null || v === undefined ? '—' : nombre(v, d, signe) + NBSP + '%');
export const cote = (v) => (v ? v.toFixed(2) : '—');
export const pluriel = (n, mot) => `${nombre(n)} ${mot}${n > 1 ? 's' : ''}`;
export const sens = (v) => (Math.abs(v) < 1e-9 ? '' : v > 0 ? 'gain' : 'perte');

const MOIS = ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.'];
export const mois = (d) => MOIS[d.getUTCMonth()];
// Les instants du serveur sont a l'heure de Paris, sans fuseau : on les lit en
// UTC et on n'y touche plus, sinon un visiteur a Montreal verrait d'autres heures.
export const lire = (iso) => new Date(iso.length === 10 ? `${iso}T00:00Z` : `${iso}Z`);
export const jour = (d) => `${d.getUTCDate()} ${mois(d)}`;
export const heure = (d) => d.toISOString().slice(11, 16);
export function quand(iso, maintenant) {
  if (!iso) return 'heure inconnue';
  const d = lire(iso), ecart = Math.round((Date.parse(iso.slice(0, 10)) - Date.parse(maintenant.slice(0, 10))) / 864e5);
  if (ecart === 0) return heure(d);
  if (ecart === 1) return `demain ${heure(d)}`;
  if (ecart === -1) return `hier ${heure(d)}`;
  return `${jour(d)} ${heure(d)}`;
}
export const dateLongue = (iso) => {
  const t = new Intl.DateTimeFormat('fr-FR', { weekday: 'long', day: 'numeric', month: 'long', timeZone: 'UTC' }).format(lire(iso));
  return t[0].toUpperCase() + t.slice(1);
};
export const SURFACES = { Dur: 'dur', 'Terre battue': 'terre', Gazon: 'gazon' };
export const teinte = (s) => `var(--${SURFACES[s] ?? 'neutre'})`;
