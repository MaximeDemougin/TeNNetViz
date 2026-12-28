// Les calculs, sans une ligne d'affichage. Les memes que `calculs.py`, sur les
// memes paris : `web/tests/test_calculs.py` compare les deux, chiffre a chiffre.
// Ils vivent ici pour qu'un filtre se voie tout de suite, sans aller-retour.
import { JOUR, JOURS, MOIS, date, instant, jourDe } from './format.js';

export const Z90 = 1.6449, MATCHS_MIN = 30;
const TRANCHES_COTE = [[0, 1.5, 'moins de 1.50'], [1.5, 2, '1.50 à 2.00'], [2, 2.5, '2.00 à 2.50'], [2.5, 3, '2.50 à 3.00'], [3, 5, '3.00 à 5.00'], [5, Infinity, '5.00 et plus']];
const TRANCHES_MARGE = [[-Infinity, 0, 'négative'], [0, 2, '0 à 2 %'], [2, 5, '2 à 5 %'], [5, 10, '5 à 10 %'], [10, 20, '10 à 20 %'], [20, Infinity, '20 % et plus']];
const tranche = (v, T) => T.find(([a, b]) => v >= a && v < b)?.[2] ?? null;
export const DIMENSIONS = ['Compétition', 'Type de tournoi', 'Surface', 'Cote', 'Marge', 'Tour', 'Mois', 'Semaine', 'Jour', 'Jour de la semaine'];
/** « ATP, Challenger », « WTA 500 », « Doubles, Grand Chelem » : la categorie, sans le circuit. */
const CATEGORIES = [[/chelem/i, 'Grand Chelem'], [/1000/, '1000'], [/250|500/, '250 et 500'], [/challenger/i, 'Challenger']], categorie = (n) => (n ? CATEGORIES.find(([r]) => r.test(n))?.[1] ?? 'Autres' : null);
export const TEMPS = ['Mois', 'Semaine', 'Jour', 'Jour de la semaine'];
export const ORDRES = {
  Compétition: ['ATP', 'WTA', 'Doubles'], Surface: ['Dur', 'Terre battue', 'Gazon'],
  Tour: ['Round Robin', '64es de finale', '32es de finale', '16es de finale', '8es de finale', 'Quart de finale', 'Demi-finale', 'Finale'],
  Cote: TRANCHES_COTE.map((t) => t[2]), Marge: TRANCHES_MARGE.map((t) => t[2]), Catégorie: [...CATEGORIES.map((c) => c[1]), 'Autres'], 'Jour de la semaine': JOURS,
};

/** Les lignes du serveur, en objets. Les montants bruts restent dans `€` ; ce
    que tout le site additionne (`mise`, `gain`, `attendu`) suit l'unite. */
export function lire({ colonnes, lignes }, unites = false) {
  return lignes.map((l, rang) => {
    const o = Object.fromEntries(colonnes.map((c, i) => [c, l[i]])), t = instant(o.quand), jour = jourDe(t), x = new Date(t);
    const lundi = jour - ((x.getUTCDay() + 6) % 7), an = x.getUTCFullYear(), mois = x.getUTCMonth(), base = unites ? o.mise || 0 : 1;
    const marge = o.cote && o.juste ? (o.cote / o.juste - 1) * 100 : null, [a, b] = o.match.split(' - ');
    const g = { Compétition: o.circuit, 'Type de tournoi': o.niveau, Catégorie: categorie(o.niveau), 'Nom du tournoi': o.tournoi, Surface: o.surface, Tour: o.tour, Cote: tranche(o.cote, TRANCHES_COTE), Marge: tranche(marge, TRANCHES_MARGE),
      Mois: `${MOIS[mois]} ${an}`, Semaine: `sem. du ${date(lundi)}`, Jour: date(jour, true), 'Jour de la semaine': JOURS[(x.getUTCDay() + 6) % 7], Joueur: o.joueur };
    return { ...o, rang, t, jour, marge, adverse: o.joueur === a ? b : a, brut: { mise: o.mise ?? 0, gain: o.gain ?? 0, attendu: o.attendu ?? 0 },
      mise: unites ? 1 : o.mise ?? 0, gain: base ? (o.gain ?? 0) / base : 0, attendu: base ? (o.attendu ?? 0) / base : 0, g,
      periode: { Mois: [Date.UTC(an, mois, 1) / JOUR, Date.UTC(an, mois + 1, 0) / JOUR], Semaine: [lundi, lundi + 6], Jour: [jour, jour] },
      texte: sansAccents([o.match, o.tournoi, o.score, o.circuit, o.surface, o.niveau].join(' ')) };
  });
}
export const sansAccents = (s) => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();

export function synthese(d) {
  let mise = 0, gain = 0, attendu = 0, gagnes = 0, cotes = 0;
  for (const o of d) { mise += o.mise; gain += o.gain; attendu += o.attendu; gagnes += o.gain > 0; cotes += o.cote ?? 0; }
  const n = d.length;
  return { paris: n, mise, gain, attendu, gagnes, taux: n ? (gagnes / n) * 100 : null, cote: n ? cotes / n : null,
    roi: mise ? (gain / mise) * 100 : null, roiAttendu: mise ? (attendu / mise) * 100 : null };
}

// ── La part du hasard ─────────────────────────────────────────────────
/** La variance du gain, portee par la PREMIERE ligne de chaque match : deux
    paris sur la meme rencontre gagnent ou perdent ensemble. */
function variances(d) {
  const M = new Map(), out = new Float64Array(d.length);
  d.forEach((o, i) => {
    const m = M.get(o.id), retour = o.mise * (o.cote ?? 0);
    if (m) m.ecart += o.joueur === m.joueur ? retour : -retour;
    else M.set(o.id, { i, joueur: o.joueur, ecart: retour, juste: o.juste > 1 ? o.juste : o.cote });
  });
  for (const m of M.values()) { const p = m.juste ? Math.min(1, Math.max(0, 1 / m.juste)) : 0.5; out[m.i] = m.ecart ** 2 * p * (1 - p); }
  return { out, matchs: M.size };
}
/** Autour de l'attendu, la zone ou le resultat tombe neuf fois sur dix SI le
    modele voit juste : la demi-largeur, pari apres pari. */
export function bande(d) { let v = 0; return Array.from(variances(d).out, (x) => Z90 * Math.sqrt((v += x))); }
export function hasard(d) {
  const { out, matchs } = variances(d), sigma = Math.sqrt(out.reduce((a, b) => a + b, 0));
  if (matchs < MATCHS_MIN || !(sigma > 0)) return null;
  const s = synthese(d), ecart = s.gain - s.attendu, z = ecart / sigma, chances = queue(Math.abs(z));
  return { ecart, z, chances, demi: Z90 * sigma, etat: chances >= 0.1 ? 'normal' : ecart < 0 ? 'bas' : 'haut' };
}
/** P(Z > z), a 1e-7 pres (Abramowitz et Stegun, 26.2.17). */
function queue(z) {
  const t = 1 / (1 + 0.2316419 * z);
  return Math.exp((-z * z) / 2) / Math.sqrt(2 * Math.PI) * t * (0.31938153 + t * (-0.356563782 + t * (1.781477937 + t * (-1.821255978 + t * 1.330274429))));
}

// ── Les decoupages ────────────────────────────────────────────────────
function alea(graine) { let a = graine; return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const quantile = (tri, q) => { const p = (tri.length - 1) * q, i = Math.floor(p); return tri[i] + ((tri[i + 1] ?? tri[i]) - tri[i]) * (p - i); };
/** La fourchette du ROI, en % : on retire les MATCHS au sort, avec remise. */
export function fourchette(d, tirages = 1000) {
  const M = new Map();
  for (const o of d) { const m = M.get(o.id); if (m) { m[0] += o.gain; m[1] += o.mise; } else M.set(o.id, [o.gain, o.mise]); }
  const n = M.size;
  if (n < MATCHS_MIN) return { matchs: n, bas: null, haut: null, verdict: 'trop peu' };
  const g = Float64Array.from(M.values(), (m) => m[0]), k = Float64Array.from(M.values(), (m) => m[1]), r = alea(7), roi = new Float64Array(tirages);
  for (let i = 0; i < tirages; i++) { let a = 0, b = 0; for (let j = 0; j < n; j++) { const x = (r() * n) | 0; a += g[x]; b += k[x]; } roi[i] = (a / Math.max(b, 1e-9)) * 100; }
  roi.sort();
  const bas = quantile(roi, 0.05), haut = quantile(roi, 0.95);
  return { matchs: n, bas, haut, verdict: bas > 0 ? 'gagnant' : haut < 0 ? 'perdant' : 'hasard' };
}
export function regrouper(d, dimension) {
  const G = new Map();
  for (const o of d) { const v = o.g[dimension]; if (!v) continue; const l = G.get(v); if (l) l.push(o); else G.set(v, [o]); }
  const ordre = ORDRES[dimension], out = Array.from(G, ([nom, paris]) => ({ nom, liste: paris, debut: paris[0].periode[dimension]?.[0] ?? 0, ...synthese(paris) }));
  const rang = (n) => { const i = ordre.indexOf(n); return i < 0 ? 99 : i; };
  return out.sort((a, b) => (ordre ? rang(a.nom) - rang(b.nom) : TEMPS.includes(dimension) ? b.debut - a.debut : b.paris - a.paris));
}
/** Les groupes d'un pari pas encore regle : de quoi lui appliquer les memes filtres. */
export const groupes = (o) => ({ Compétition: o.circuit, 'Type de tournoi': o.niveau, Catégorie: categorie(o.niveau), 'Nom du tournoi': o.tournoi, Surface: o.surface, Tour: o.tour, Cote: tranche(o.cote, TRANCHES_COTE), Marge: tranche(o.marge, TRANCHES_MARGE), Joueur: o.joueur });
/** Ce qui sort du hasard, toutes categories confondues -- et combien le hasard
    seul en ferait sortir : une liste de trouvailles sans ce chiffre ment. */
export function trouvailles(d) {
  const juges = ['Compétition', 'Type de tournoi', 'Surface', 'Cote', 'Marge', 'Tour'].flatMap((dimension) =>
    regrouper(d, dimension).map((r) => ({ dimension, ...r, ...fourchette(r.liste) }))).filter((r) => r.verdict !== 'trop peu');
  return { juges: juges.length, attendues: juges.length * 0.1, sorties: juges.filter((r) => r.verdict !== 'hasard').sort((a, b) => b.roi - a.roi) };
}

// ── Le risque ─────────────────────────────────────────────────────────
/** Le sommet de depart est ZERO : une saison qui commence par perdre est deja en baisse. */
export function creux(d) {
  if (!d.length) return null;
  let c = 0, haut = 0, pire = 0, fond = -1;
  const serie = d.map((o, i) => { c += o.gain; haut = Math.max(haut, c); const b = c - haut; if (b < pire) { pire = b; fond = i; } return b; });
  if (fond < 0) return { serie, pire: 0, actuel: serie.at(-1), debut: null, fond: null, retour: null };
  let a = fond; while (a > 0 && serie[a - 1] !== 0) a--;
  const r = serie.findIndex((b, i) => i > fond && b === 0);
  return { serie, pire, actuel: serie.at(-1), debut: d[a ? a - 1 : 0].t, fond: d[fond].t, retour: r < 0 ? null : d[r].t };
}
export function suites(d) {
  const out = [];
  for (const o of d) { const g = o.gain > 0, s = out.at(-1); if (s?.gagnee === g) { s.longueur++; s.fin = o.t; s.gain += o.gain; } else out.push({ gagnee: g, longueur: 1, debut: o.t, fin: o.t, gain: o.gain }); }
  return out;
}
/** Rejoue au hasard les paris passes. C'est l'avenir TEL QUE LE PASSE : si
    l'avantage disparait, la projection ne le saura pas. */
export function projection(d, { capital, part, kelly = 0, plafond = 1, horizon = 500, trajectoires = 600, perteMax = 50 }) {
  const t = d.filter((o) => o.brut.mise > 0 && (!kelly || (o.cote > 1 && o.juste > 1)));
  if (t.length < MATCHS_MIN) return null;
  const r = alea(42), rend = Float64Array.from(t, (o) => o.brut.gain / o.brut.mise);
  const parts = Float64Array.from(t, (o) => { if (!kelly) return part / 100; const b = o.cote - 1, p = 1 / o.juste; return Math.min(Math.max((b * p - (1 - p)) / b, 0) * kelly, plafond / 100); });
  const pas = Math.max(1, Math.round(horizon / 60)), colonnes = [], seuil = capital * (1 - perteMax / 100), soldes = new Float64Array(trajectoires).fill(capital), sommets = Float64Array.from(soldes), pires = new Float64Array(trajectoires), bas = Float64Array.from(soldes);
  const noter = (k) => { const s = Float64Array.from(soldes).sort(); colonnes.push({ k, bas: quantile(s, 0.05), milieu: quantile(s, 0.5), haut: quantile(s, 0.95) }); };
  noter(0);
  for (let k = 1; k <= horizon; k++) {
    for (let i = 0; i < trajectoires; i++) { const x = (r() * t.length) | 0, s = (soldes[i] += soldes[i] * parts[x] * rend[x]); if (s > sommets[i]) sommets[i] = s; if (s < bas[i]) bas[i] = s; const b = 1 - s / sommets[i]; if (b > pires[i]) pires[i] = b; }
    if (k % pas === 0 || k === horizon) noter(k);
  }
  const compte = (f) => { let n = 0; for (let i = 0; i < trajectoires; i++) n += f(i); return (n / trajectoires) * 100; };
  return { colonnes, enPerte: compte((i) => soldes[i] < capital), arret: compte((i) => bas[i] <= seuil), baisse: quantile(pires.sort(), 0.5) * 100 };
}

// ── Le modele ─────────────────────────────────────────────────────────
export const pourLeModele = (d) => d.filter((o) => o.cote > 1 && o.juste > 1).map((o) => ({ o, p: 1 / o.juste, k: 1 / o.cote, y: o.gain > 0 ? 1 : 0 }));
export function fiabilite(t, paliers = 8) {
  if (t.length < paliers * 5) paliers = Math.max(1, Math.floor(t.length / 5));
  if (paliers < 2) return [];
  const tri = t.map((x) => x.p).sort((a, b) => a - b), bords = [...new Set(Array.from({ length: paliers + 1 }, (_, i) => quantile(tri, i / paliers)))];
  return bords.slice(1).map((b, i) => t.filter((x) => (i === 0 ? x.p >= bords[0] : x.p > bords[i]) && x.p <= b)).filter((l) => l.length).map((l) => {
    const n = l.length, p = l.reduce((a, x) => a + x.y, 0) / n, z = Z90, c = (p + z ** 2 / (2 * n)) / (1 + z ** 2 / n), e = (z * Math.sqrt((p * (1 - p)) / n + z ** 2 / (4 * n ** 2))) / (1 + z ** 2 / n);
    return { paris: n, annonce: l.reduce((a, x) => a + x.p, 0) / n, observe: p, bas: c - e, haut: c + e };
  });
}
export function notes(t) {
  const n = t.length;
  if (!n) return null;
  const moy = (f) => t.reduce((a, x) => a + f(x), 0) / n, annonce = moy((x) => x.p), observe = moy((x) => x.y);
  const ecarts = t.map((x) => (x.k - x.y) ** 2 - (x.p - x.y) ** 2), m = ecarts.reduce((a, b) => a + b, 0) / n;
  const disp = n > 1 ? Math.sqrt(ecarts.reduce((a, e) => a + (e - m) ** 2, 0) / (n - 1)) / Math.sqrt(n) : 0, z = disp > 0 ? m / disp : 0;
  const za = (observe - annonce) / Math.max(Math.sqrt(moy((x) => x.p * (1 - x.p)) / n), 1e-9);
  // En dessous de zero ou au-dessus d'un, un logarithme s'envole : on borne, comme Python.
  const b = (p) => Math.min(1 - 1e-9, Math.max(1e-9, p)), perte = (k) => -moy((x) => (x.y ? Math.log(b(x[k])) : Math.log(1 - b(x[k]))));
  // Huit tranches de MEME largeur, comme `notes_du_modele` : pas celles du graphique.
  const bacs = Array.from({ length: 8 }, () => [0, 0, 0]); for (const x of t) { const k = bacs[Math.min(7, Math.max(0, Math.floor(x.p * 8)))]; k[0]++; k[1] += x.p; k[2] += x.y; }
  const ece = bacs.reduce((a, [m, p, y]) => (m ? a + (m / n) * Math.abs(y / m - p / m) : a), 0);
  return { paris: n, logloss: perte('p'), loglossMarche: perte('k'), ece: ece * 100, annonce: annonce * 100, observe: observe * 100, brier: moy((x) => (x.p - x.y) ** 2), brierMarche: moy((x) => (x.k - x.y) ** 2),
    marche: z > Z90 ? 'mieux' : z < -Z90 ? 'moins bien' : 'egal', juste: Math.abs(za) < Z90 };
}

// ── Croiser, glisser ──────────────────────────────────────────────────
/** Deux decoupages a la fois : une case par couple, avec ses paris. */
export function croiser(d, lignes, colonnes) {
  const L = regrouper(d, lignes), C = regrouper(d, colonnes).map(({ liste, ...c }) => c);
  return { colonnes: C, lignes: L.map(({ liste, ...l }) => { const G = new Map(regrouper(liste, colonnes).map((g) => [g.nom, g])); return { ...l, cases: C.map((c) => { const g = G.get(c.nom); return g ? (({ liste: _, ...x }) => x)(g) : null; }) }; }) };
}
/** Le rendement des `n` derniers paris, pari apres pari. */
export function glissant(d, n = 50) {
  let g = 0, m = 0; const out = [];
  d.forEach((o, i) => { g += o.gain; m += o.mise; if (i >= n) { g -= d[i - n].gain; m -= d[i - n].mise; } if (i >= n - 1) out.push([i, m ? (g / m) * 100 : 0]); });
  return out;
}

// ── Les joueurs ───────────────────────────────────────────────────────
export function joueurs(d) {
  const J = new Map();
  for (const o of d) { const l = J.get(o.joueur); if (l) l.push(o); else J.set(o.joueur, [o]); }
  return Array.from(J, ([nom, l]) => ({ nom, circuit: l[0].circuit, dernier: l.at(-1).t, liste: l, ...synthese(l) })).sort((a, b) => b.paris - a.paris || b.gain - a.gain);
}
