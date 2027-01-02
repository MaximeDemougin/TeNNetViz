// Le serveur, ou la demonstration embarquee (un fichier seul, sans serveur).
// Adresses RELATIVES : le site peut vivre sous « /tennet/ » d'une adresse partagee.
const embarquee = globalThis.__TENNET_DEMO__;
export const sansServeur = Boolean(embarquee);

export class Refus extends Error {
  constructor(message, statut) { super(message); this.statut = statut; }
}
async function appeler(chemin, options = {}) {
  let r;
  try {
    r = await fetch(chemin, { credentials: 'same-origin', ...options });
  } catch {
    throw new Refus('Le serveur ne répond pas. Vérifie ta connexion, puis réessaie.', 0);
  }
  const corps = await r.json().catch(() => ({}));
  if (!r.ok) throw new Refus(typeof corps.detail === 'string' ? corps.detail : 'La demande a échoué. Réessaie.', r.status);
  return corps;
}
const poster = (chemin, corps) =>
  appeler(chemin, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corps ?? {}) });
async function lire(chemin, params = {}) {
  const q = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== null && v !== undefined && v !== '')).toString();
  if (!embarquee) return appeler(`api/${chemin}${q ? `?${q}` : ''}`);
  const cle = [chemin, params.saison ?? params.ids ?? params.id].filter(Boolean).join('|'), v = embarquee[cle] ?? embarquee[chemin];
  if (!v) throw new Refus('Ce détail n’est pas dans la démonstration.', 404);
  return v;
}

export const session = () => (embarquee ? Promise.resolve({ connecte: false, demo: true }) : appeler('api/session'));
export const deconnecter = () => (embarquee ? Promise.resolve({}) : poster('api/deconnexion'));
export async function connecter(identifiant, passe) {
  if (!embarquee) return poster('api/connexion', { identifiant, passe });
  if (identifiant.trim().toLowerCase() !== 'demo' || passe !== 'demo') throw new Refus('Identifiant ou mot de passe incorrect.', 401);
  return { connecte: true, nom: 'demo', demo: true, superviseur: true };
}
/** Un code par email : la premiere fois sur un appareil, ou a la place du mot de passe. */
export const demanderUnCode = (identifiant) => poster('api/connexion/code', { identifiant });
export const verifierLeCode = (code) => poster('api/connexion/verifier', { code });
export const compte = () => lire('compte');
export const changerDePasse = (nouveau, actuel) => poster('api/compte/passe', { nouveau, actuel });
export const deconnecterAppareil = (id) => poster('api/compte/deconnecter', { id });
/** `vite` : ce que le serveur savait deja, tout de suite ; `perime` dit s'il faut relire. */
export const suivi = (vite) => lire('suivi', { vite });
export const paris = (saison, vite) => lire('paris', { saison, vite });
export const fiche = ({ id, tennet, circuit, match, a, b }) => lire('fiche', { id, tennet, circuit, match: match ?? (a && b ? `${a.nom} - ${b.nom}` : '') });
export const direct = () => lire('direct');
export const sante = () => lire('sante');
export const supervision = () => lire('supervision');
/** `vu` : l'empreinte de ce qu'on a deja ; pareil, le serveur ne renvoie rien. */
export const journal = (noeud, quoi, problemes, vu) => lire('supervision/journal', { noeud, quoi, problemes, vu });
export const caisse = () => lire('caisse');
export const noterUnMouvement = (m) => poster('api/caisse/noter', m);
export const retirerUnMouvement = (id) => poster('api/caisse/retirer', { id });
export const separer = (t) => poster('api/caisse/separer', { t });
export const noterUnFrais = (f) => poster('api/frais', f);
export const retirerUnFrais = (id) => poster('api/frais/retirer', { id });
export const corrigerMouvement = (t, montant) => poster('api/caisse', { t, montant });
export const couverture = (debut) => lire('couverture', { debut });
export const cotes = () => lire('cotes');
export const collecte = () => lire('collecte');
export const matchCollecte = (ids) => lire('collecte/match', { ids });
