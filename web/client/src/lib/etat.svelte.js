// L'etat du site : ce qu'on a recu, ce qu'on filtre, ou l'on est. Tout le
// reste s'en DEDUIT -- aucune page ne garde de copie d'un total.
import * as api from './api.js';
import { lire, sansAccents } from './calculs.js';
import { NBSP, borner, instant, jourDe, nombre } from './format.js';
import { garder, lireGarde } from './garde.js';

const vides = () => ({ per: null, chemin: [] });
/** Ou l'on descend ensuite, quand on n'a rien choisi. */
export const DESCENTE = ['Compétition', 'Surface', 'Cote', 'Mois', 'Tour', 'Type de tournoi', 'Marge', 'Jour de la semaine'];

class Etat {
  acces = $state('attente'); demo = $state(false); nom = $state(''); panne = $state('');
  page = $state('saison');
  unites = $state(lireGarde('unites') === '1');
  brut = $state.raw(null); suivi = $state.raw(null); occupe = $state(false);
  f = $state(vides());
  fiche = $state.raw(null);
  ecoule = $state(0); #recu = 0; #demande = 0;

  paris = $derived(this.brut ? lire(this.brut, this.unites) : []);
  retenus = $derived.by(() => filtrer(this.paris, this.f));
  maintenant = $derived(this.suivi ? instant(this.suivi.maintenant) + this.ecoule : NaN);
  saison = $derived(this.brut?.saison ?? null);
  enCours = $derived(this.saison !== null && this.saison === this.suivi?.saisons[0]);
  occasions = $derived((this.suivi?.a_venir ?? []).filter((m) => m.a.ok || m.b.ok));
  alertes = $derived((this.suivi?.points ?? []).filter((p) => p.niveau !== 'ok'));
  circuit = $derived(this.f.chemin.find((c) => c.dimension === 'Compétition')?.nom ?? null);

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

  /** Chaque pas laisse une trace : le bouton retour remonte d'un cran. */
  aller(f) { this.f = { per: null, chemin: [], ...f }; try { history.pushState($state.snapshot(this.f), ''); } catch { /* cadre sans historique */ } }
  effacer() { this.aller({}); }
  choisirPeriode(per) { this.aller({ per, chemin: this.f.chemin }); }
  basculerUnites() { this.unites = !this.unites; garder('unites', this.unites ? '1' : '0'); }
  /** Descendre d'un cran : le chemin EST le filtre. */
  plonger(dimension, nom) { this.aller({ per: this.f.per, chemin: [...this.f.chemin.filter((c) => c.dimension !== dimension), { dimension, nom }] }); }
  remonter(rang) { this.aller({ per: this.f.per, chemin: this.f.chemin.slice(0, rang) }); }
  /** Les n derniers jours, aujourd'hui compris. */
  derniers(n) { const b = jourDe(this.maintenant); return [b - n + 1, b]; }
  /** Une periode est-elle « les n derniers jours » ? */
  dernierJours(p) { return [7, 30, 90].find((n) => this.derniers(n)[0] === p[0] && this.derniers(n)[1] === p[1]) ?? null; }
}
export const filtrer = (d, f) => d.filter((o) => (!f.per || (o.jour >= f.per[0] && o.jour <= f.per[1])) && f.chemin.every((c) => o.g[c.dimension] === c.nom));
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
