// Un jeu de filtres. Les pages d'analyse partagent celui du site ; « Paris en
// cours » et « Matchs a venir » ont chacune le leur.
export const vides = () => ({ per: null, filtres: {}, bornes: {} });
/** On compare ce qui est ECRIT : une cote de 2,004 s'affiche 2.00, « jusqu'a 2 » la garde. */
export const lireBorne = { cote: (o) => rond(o.cote, 2), marge: (o) => rond(o.marge, 1), mise: (o) => rond(o.brut?.mise ?? o.mise, 2) };
const rond = (v, k) => (v === null || v === undefined ? null : +v.toFixed(k));
const dans = (v, [a, b]) => v !== null && (a === null || v >= a) && (b === null || v <= b);
/** `sauf` : pour qu'un tableau montre tous ses groupes, meme quand l'un est choisi. */
export function filtrer(d, f, sauf = '') {
  const F = Object.entries(f.filtres).filter(([k]) => k !== sauf), B = Object.entries(f.bornes ?? {}).filter(([k]) => k !== sauf);
  return d.filter((o) => (!f.per || (o.jour >= f.per[0] && o.jour <= f.per[1])) && F.every(([k, noms]) => noms.includes(o.g[k])) && B.every(([k, b]) => dans(lireBorne[k](o), b)));
}

export class Filtre {
  f = $state(vides());
  aller(f) { this.f = { ...vides(), ...f }; }
  effacer() { this.aller({}); }
  choisirPeriode(per) { this.aller({ ...this.f, per }); }
  poser(dimension, noms) { const { [dimension]: _, ...reste } = this.f.filtres; this.aller({ ...this.f, filtres: noms.length ? { ...reste, [dimension]: noms } : reste }); }
  basculer(dimension, nom) { const l = this.f.filtres[dimension] ?? []; this.poser(dimension, l.includes(nom) ? l.filter((x) => x !== nom) : [...l, nom]); }
  estFiltre(dimension, nom) { return this.f.filtres[dimension]?.includes(nom) ?? false; }
  /** [bas, haut], l'un ou l'autre null : sans limite de ce cote. */
  borner(cle, b) { const { [cle]: _, ...reste } = this.f.bornes; this.aller({ ...this.f, bornes: b && (b[0] !== null || b[1] !== null) ? { ...reste, [cle]: b } : reste }); }
}
