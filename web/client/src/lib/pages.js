// Le menu. `filtres` : la page lit les paris regles, donc les filtres y servent.
export const MENU = [
  { nom: 'Suivi', pages: [
    { cle: 'dashboard', nom: 'Dashboard', icone: 'dashboard', filtres: true },
    { cle: 'paris-en-cours', nom: 'Paris en cours', icone: 'balle' },
    { cle: 'matchs-a-venir', nom: 'Matchs à venir', icone: 'calendrier' },
    { cle: 'en-direct', nom: 'En direct', icone: 'direct' }] },
  { nom: 'Analyse', pages: [
    { cle: 'historique', nom: 'Historique', icone: 'liste', filtres: true },
    { cle: 'calendrier', nom: 'Calendrier', icone: 'horloge', filtres: true },
    { cle: 'joueurs', nom: 'Joueurs', icone: 'joueur', filtres: true },
    { cle: 'modele', nom: 'Modèle', icone: 'attendu', filtres: true },
    { cle: 'risque', nom: 'Risque', icone: 'baisse', filtres: true }] },
  { nom: 'Machines', pages: [{ cle: 'sante', nom: 'Santé', icone: 'sante' }] },
];
export const CLES = MENU.flatMap((g) => g.pages.map((p) => p.cle));
