// Cinq portes, pas plus. Le reste se range derriere « Plus ».
export const PORTES = [
  { cle: 'saison', nom: 'Saison', icone: 'gain' }, { cle: 'en-jeu', nom: 'En jeu', icone: 'balle' }, { cle: 'a-venir', nom: 'À venir', icone: 'calendrier' },
  { cle: 'direct', nom: 'Direct', icone: 'direct' }, { cle: 'plus', nom: 'Plus', icone: 'plus' }];
export const DERRIERE = [
  { cle: 'paris', nom: 'Tous les paris', dit: 'Un par un, avec la recherche' }, { cle: 'calendrier', nom: 'Calendrier', dit: 'Jour par jour, et contre la saison d’avant' }, { cle: 'joueurs', nom: 'Joueurs', dit: 'Ceux sur qui tu as parié' },
  { cle: 'modele', nom: 'Modèle', dit: 'Ce qu’il annonce, ce qui arrive' }, { cle: 'risque', nom: 'Risque', dit: 'Les baisses, les séries, et la suite' }, { cle: 'sante', nom: 'Santé des machines', dit: 'Cotes, résultats, marchés OrbitX' }];
export const CLES = [...PORTES, ...DERRIERE].map((p) => p.cle);
export const NOMS = Object.fromEntries([...PORTES, ...DERRIERE].map((p) => [p.cle, p.nom]));
