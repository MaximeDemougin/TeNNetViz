/** Le menu de gauche. Les trois premieres pages passent sous le pouce au telephone. */
export const MENU = [
  { nom: '', pages: [{ cle: 'dashboard', nom: 'Dashboard', icone: 'dashboard' }, { cle: 'en-jeu', nom: 'Paris en cours', court: 'En cours', icone: 'balle' }, { cle: 'a-venir', nom: 'Matchs à venir', court: 'À venir', icone: 'calendrier' }] },
  { nom: 'Analyse', pages: [{ cle: 'paris', nom: 'Historique', icone: 'liste' }, { cle: 'calendrier', nom: 'Calendrier', icone: 'calendrier' }, { cle: 'joueurs', nom: 'Joueurs', icone: 'joueur' }, { cle: 'modele', nom: 'Calibration', icone: 'attendu' }, { cle: 'bankroll', nom: 'Bankroll', icone: 'mise' }, { cle: 'risque', nom: 'Risque', icone: 'baisse' }] },
  { nom: 'Machines', pages: [{ cle: 'sante', nom: 'Alertes', icone: 'sante' }, { cle: 'supervision', nom: 'Supervision', icone: 'serveur', reserve: true }] }];
const TOUTES = MENU.flatMap((g) => g.pages);
/** Le menu de celui qui regarde : une page reservee n'y est que pour qui tient les comptes. */
export const menu = (tout) => (tout ? MENU : MENU.map((g) => ({ ...g, pages: g.pages.filter((p) => !p.reserve) })));
export const reservee = (cle) => TOUTES.some((p) => p.cle === cle && p.reserve);
/** La page d'a cote, dans l'ordre du menu. */
export const voisin = (cle, sens, tout) => { const l = menu(tout).flatMap((g) => g.pages); return l[l.findIndex((p) => p.cle === cle) + sens]; };
export const CLES = TOUTES.map((p) => p.cle);
export const NOMS = Object.fromEntries(TOUTES.map((p) => [p.cle, p.nom]));
