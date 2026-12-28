// Le serveur, ou la demonstration embarquee (un fichier seul, sans serveur).
const embarquee = globalThis.__TENNET_DEMO__;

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

export const session = () => (embarquee ? Promise.resolve({ connecte: false, demo: true }) : appeler('/api/session'));
export const deconnecter = () => (embarquee ? Promise.resolve({}) : poster('/api/deconnexion'));
export async function connecter(identifiant, passe) {
  if (!embarquee) return poster('/api/connexion', { identifiant, passe });
  if (identifiant.trim().toLowerCase() !== 'demo' || passe !== 'demo') throw new Refus('Identifiant ou mot de passe incorrect.', 401);
  return { connecte: true, nom: 'demo', demo: true };
}
export function accueil({ saison, unites }) {
  if (embarquee) return Promise.resolve(embarquee[`${saison ?? embarquee.saison}|${unites ? 1 : 0}`]);
  const q = new URLSearchParams({ unites: String(unites) });
  if (saison) q.set('saison', saison);
  return appeler(`/api/accueil?${q}`);
}
