/** Le menu de gauche. Les quatre premieres pages passent sous le pouce au telephone. */
export const MENU = [
  { nom: '', pages: [{ cle: 'dashboard', nom: 'Dashboard', icone: 'dashboard' }, { cle: 'en-jeu', nom: 'Paris en cours', court: 'En cours', icone: 'balle' }, { cle: 'a-venir', nom: 'Matchs à venir', court: 'À venir', icone: 'calendrier' }, { cle: 'direct', nom: 'En direct', court: 'Direct', icone: 'direct' }] },
  { nom: 'Analyse', pages: [{ cle: 'paris', nom: 'Historique', icone: 'liste' }, { cle: 'calendrier', nom: 'Calendrier', icone: 'calendrier' }, { cle: 'joueurs', nom: 'Joueurs', icone: 'joueur' }, { cle: 'modele', nom: 'Calibration', icone: 'attendu' }, { cle: 'bankroll', nom: 'Bankroll', icone: 'mise' }, { cle: 'risque', nom: 'Risque', icone: 'baisse' }] },
  { nom: 'Machines', pages: [{ cle: 'sante', nom: 'Alertes', icone: 'sante' }] }];
const TOUTES = MENU.flatMap((g) => g.pages);
/** La page d'a cote, dans l'ordre du menu. */
export const voisin = (cle, sens) => TOUTES[TOUTES.findIndex((p) => p.cle === cle) + sens];
export const CLES = TOUTES.map((p) => p.cle);
export const NOMS = Object.fromEntries(TOUTES.map((p) => [p.cle, p.nom]));
