import { sansServeur } from './api.js';
/** Un CSV que le tableur ouvre en francais : point-virgule, virgule decimale. */
export async function exporter(nom, colonnes, lignes) {
  const champ = (v) => { const t = typeof v === 'number' ? String(+v.toFixed(4)).replace('.', ',') : String(v ?? ''); return /[;"\n]/.test(t) ? `"${t.replaceAll('"', '""')}"` : t; };
  const texte = [colonnes.map((c) => c[0]), ...lignes.map((o) => colonnes.map((c) => champ(c[1](o))))].map((l) => l.join(';')).join('\n');
  // Une page embarquee n'a pas le droit de telecharger : on copie.
  if (sansServeur) return navigator.clipboard.writeText(texte).then(() => 'Copié', () => 'Copie refusée');
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([`\ufeff${texte}`], { type: 'text/csv;charset=utf-8' })); a.download = nom; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  return 'Exporté';
}
export const COLONNES_PARIS = [['date', (o) => o.quand.replace('T', ' ')], ['match', (o) => o.match], ['pari', (o) => o.joueur], ['competition', (o) => o.circuit], ['tournoi', (o) => o.tournoi], ['type', (o) => o.niveau], ['tour', (o) => o.tour], ['surface', (o) => o.surface], ['score', (o) => o.score], ['cote', (o) => o.cote], ['cote juste', (o) => o.juste], ['mise', (o) => o.mise], ['gain', (o) => o.gain], ['attendu', (o) => o.attendu]];
