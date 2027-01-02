// Ce qu'un pari dit de son match.
/** Les sets, le vainqueur en tete. Un score abandonne reste ecrit tel quel. */
export function sets(o) {
  const S = (o.score ?? '').split(/\s+/).map((x) => /^(\d+)-(\d+)/.exec(x)?.slice(1).map(Number));
  if (!S.length || S.some((x) => !x)) return null;
  return S.filter(([a, b]) => a > b).length * 2 >= S.length ? S : S.map(([a, b]) => [b, a]);
}
/** Les memes, dans l'ordre [mon joueur, l'autre]. */
export const setsDuPari = (o) => { const S = sets(o); return S && (o.gain < 0 ? S.map(([a, b]) => [b, a]) : S); };
/** Le match en cours qui porte ce pari, s'il est suivi en direct : mon joueur en tete. */
export function enDirect(direct, p) {
  // Le flux s'arrete parfois des semaines : un vieux match entre les deux memes n'est pas le leur.
  const loin = (d) => Math.abs(Date.parse(d.debut) - Date.parse(p.quand)) > 864e5;
  const m = direct?.en_cours.find((d) => !loin(d) && d.joueurs.some((j) => j.nom === p.joueur) && d.joueurs.some((j) => j.nom === p.adverse));
  if (!m) return null;
  const l = m.joueurs.filter((j) => j.cash_out !== null && j.cash_out !== undefined);
  return { set: Math.max(1, m.joueurs[0].jeux.length), joueurs: [...m.joueurs].sort((a, b) => (b.nom === p.joueur) - (a.nom === p.joueur)), sortie: l.length ? l.reduce((a, j) => a + j.cash_out, 0) : null };
}
