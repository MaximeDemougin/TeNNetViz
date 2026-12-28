// L'etat du site : ce qu'on a recu, ce qu'on filtre, ou l'on est. Tout le
// reste s'en DEDUIT -- aucune page ne garde de copie d'un total.
import * as api from './api.js';
import { lire, sansAccents, synthese } from './calculs.js';
import { NBSP, borner, instant, jourDe, nombre } from './format.js';
import { garder, lireGarde } from './garde.js';

const vides = () => ({ per: null, circuit: [], surface: [], niveau: [], ratio: [], cote: null, marge: null, libre: {} });
/** Les dimensions qui ont leur propre bouton dans le menu ; les autres passent par `libre`. */
const PROPRES = { Compétition: 'circuit', Surface: 'surface', 'Type de tournoi': 'niveau' };

class Etat {
  acces = $state('attente'); demo = $state(false); nom = $state(''); panne = $state('');
  page = $state('dashboard'); menu = $state(false);
  unites = $state(lireGarde('unites') === '1');
  brut = $state.raw(null); suivi = $state.raw(null); occupe = $state(false);
  f = $state(vides());
  fiche = $state.raw(null);
  ecoule = $state(0); #recu = 0; #demande = 0;

  paris = $derived(this.brut ? lire(this.brut, this.unites) : []);
  retenus = $derived.by(() => filtrer(this.paris, this.f));
  bornes = $derived.by(() => ({ cote: etendue(this.paris.map((o) => o.cote), 0.05), marge: etendue(this.paris.map((o) => o.marge), 0.5) }));
  maintenant = $derived(this.suivi ? instant(this.suivi.maintenant) + this.ecoule : NaN);
  saison = $derived(this.brut?.saison ?? null);
  enCours = $derived(this.saison !== null && this.saison === this.suivi?.saisons[0]);
  occasions = $derived((this.suivi?.a_venir ?? []).filter((m) => m.a.ok || m.b.ok));
  alertes = $derived((this.suivi?.points ?? []).filter((p) => p.niveau !== 'ok'));
  poses = $derived(Object.entries(this.f).reduce((n, [k, v]) => n + (k === 'libre' ? Object.keys(v).length : Array.isArray(v) && k !== 'per' && k !== 'cote' && k !== 'marge' ? (v.length ? 1 : 0) : v ? 1 : 0), 0));

  async charger(saison = this.saison) {
    const moi = ++this.#demande;
    this.occupe = true;
    try {
      const [s, p] = await Promise.all([api.suivi(), api.paris(saison)]);
      if (moi !== this.#demande) return; // deux clics rapides : seule la derniere reponse compte
      if (p.saison !== this.saison) this.f = vides();
      this.suivi = s; this.brut = p; this.#date(); this.panne = '';
    } catch (x) { if (moi === this.#demande) this.#refuser(x); } finally { if (moi === this.#demande) this.occupe = false; }
  }
  /** Chaque minute : ce qui bouge. Les paris regles ne se relisent que si un
      pari en cours a disparu -- c'est qu'il vient d'etre regle. */
  async battre() {
    try {
      const avant = new Set(this.suivi?.en_cours.map((p) => p.id + p.joueur)), s = await api.suivi();
      this.suivi = s; this.#date(); this.panne = '';
      for (const p of s.en_cours) avant.delete(p.id + p.joueur);
      if (avant.size) { const p = await api.paris(this.saison); if (p.saison === this.saison) this.brut = p; }
    } catch (x) { this.#refuser(x); }
  }
  #date() { this.#recu = performance.now(); this.ecoule = 0; }
  tic() { this.ecoule = performance.now() - this.#recu; }
  #refuser(x) { if (x.statut === 401) this.sortir(false); else this.panne = x.message; }
  async entrer(s) { this.demo = s.demo; this.nom = s.nom ?? ''; await this.charger(); if (this.brut) this.acces = 'dedans'; else if (this.panne) this.acces = 'panne'; }
  async sortir(prevenir = true) { if (prevenir) await api.deconnecter().catch(() => {}); this.brut = null; this.suivi = null; this.fiche = null; this.f = vides(); this.acces = 'dehors'; }

  effacer() { this.f = vides(); }
  basculerUnites() { this.unites = !this.unites; garder('unites', this.unites ? '1' : '0'); }
  basculer(cle, v) { const l = this.f[cle]; this.f[cle] = l.includes(v) ? l.filter((x) => x !== v) : [...l, v]; }
  /** Un clic sur une ligne d'un tableau, un morceau de barre, un jour. */
  filtrerSur(dimension, groupe) {
    if (PROPRES[dimension]) return this.basculer(PROPRES[dimension], groupe.nom);
    const p = groupe.liste?.[0].periode[dimension];
    if (p) { this.f.per = this.f.per?.[0] === p[0] && this.f.per?.[1] === p[1] ? null : p; return; }
    if (this.f.libre[dimension] === groupe.nom) delete this.f.libre[dimension]; else this.f.libre[dimension] = groupe.nom;
  }
  estFiltre(dimension, nom) { return PROPRES[dimension] ? this.f[PROPRES[dimension]].includes(nom) : this.f.libre[dimension] === nom; }
  derniers(jours) { const a = jourDe(this.maintenant) - jours + 1; return synthese(this.paris.filter((o) => o.jour >= a)); }
}
function etendue(v, pas) { const l = v.filter((x) => x !== null && Number.isFinite(x)); if (!l.length) return [0, 1]; const a = Math.floor(Math.min(...l) / pas) * pas, b = Math.ceil(Math.max(...l) / pas) * pas; return [+a.toFixed(2), +Math.max(b, a + pas).toFixed(2)]; }
export function filtrer(d, f) {
  const a = (l, v) => !l.length || l.includes(v), e = (b, v) => !b || (v !== null && v >= b[0] - 1e-6 && v <= b[1] + 1e-6), libre = Object.entries(f.libre);
  return d.filter((o) => e(f.per, o.jour) && a(f.circuit, o.circuit) && a(f.surface, o.surface) && a(f.niveau, o.niveau) && a(f.ratio, o.ratio) && e(f.cote, o.cote) && e(f.marge, o.marge) && libre.every(([k, v]) => o.g[k] === v));
}
/** « Rosmark I. » cherche ce joueur-la ; « noumara dravik » cherche les deux mots. */
export function chercher(d, q) {
  const t = sansAccents(q.trim());
  if (!t) return d;
  const exact = d.filter((o) => o.texte.includes(t));
  return exact.length ? exact : d.filter((o) => t.split(/\s+/).every((x) => o.texte.includes(x)));
}

export const etat = new Etat();
/** Un montant, dans l'unite choisie. Sans euros, tout est divise par la mise. */
export const argent = (v, signe = true, d) => (v === null || v === undefined ? '—' : nombre(v, d ?? (etat.unites ? 1 : 0), signe) + NBSP + (etat.unites ? 'u' : '€'));
export const precis = (v, signe = true) => argent(v, signe, 2);
/** Un montant BRUT du suivi, ramene a l'unite. */
export const ramener = (v, mise) => (v === null || v === undefined ? null : etat.unites ? (mise ? v / mise : 0) : v);
export { borner };
