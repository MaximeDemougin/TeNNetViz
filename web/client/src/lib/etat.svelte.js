// L'etat du site : ce qu'on a recu, ce qu'on filtre, ou l'on est. Tout le
// reste s'en DEDUIT -- aucune page ne garde de copie d'un total.
import * as api from './api.js';
import { lire, sansAccents } from './calculs.js';
import { NBSP, borner, instant, jourDe, nombre } from './format.js';
import { Filtre, filtrer, vides } from './filtre.svelte.js';
import { garder, lireGarde } from './garde.js';

const cle = (o) => `${o.id}|${o.joueur}|${o.quand}|${o.brut?.mise ?? o.mise}`;
class Etat extends Filtre {
  acces = $state('attente'); demo = $state(false); nom = $state(''); superviseur = $state(false); panne = $state('');
  page = $state('dashboard'); direct = $state.raw(null);
  unites = $state(lireGarde('unites') === '1');
  brut = $state.raw(null); suivi = $state.raw(null); occupe = $state(false); relit = $state(false);
  fiche = $state.raw(null);
  /** La liste d'ou vient la fiche : de quoi passer a la suivante. */
  suite = $state.raw([]);
  ouvrir(sujet, liste = []) { this.suite = liste; this.fiche = sujet; }
  /** Ce que la souris vise : un groupe du tableau, un pari de la liste. La courbe le montre. */
  vise = $state.raw(null); pointe = $state.raw(null);
  /** Les paris qui viennent de se regler, le temps de le dire. */
  annonces = $state.raw([]);
  ecoule = $state(0); #recu = 0; #demande = 0;

  paris = $derived(this.brut ? lire(this.brut, this.unites) : []);
  retenus = $derived.by(() => filtrer(this.paris, this.f));
  maintenant = $derived(this.suivi ? instant(this.suivi.maintenant) + this.ecoule : NaN);
  saison = $derived(this.brut?.saison ?? null);
  enCours = $derived(this.saison !== null && this.saison === this.suivi?.saisons[0]);
  occasions = $derived((this.suivi?.a_venir ?? []).filter((m) => m.a.ok || m.b.ok));
  alertes = $derived((this.suivi?.points ?? []).filter((p) => p.niveau !== 'ok'));

  async charger(saison = this.saison, vite) {
    const moi = ++this.#demande;
    this.occupe = true;
    try {
      const [s, p] = await Promise.all([api.suivi(vite), api.paris(saison, vite)]);
      if (moi !== this.#demande) return; // deux clics rapides : seule la derniere reponse compte
      if (p.saison !== this.saison) this.f = vides();
      this.suivi = s; this.brut = p; this.#date(); this.panne = '';
      return s.perime || p.perime;
    } catch (x) { if (moi === this.#demande) this.#refuser(x); } finally { if (moi === this.#demande) this.occupe = false; }
  }
  /** Chaque minute : ce qui bouge. Les paris regles ne se relisent que si un
      pari en cours a disparu -- c'est qu'il vient d'etre regle. */
  async battre() {
    try {
      const avant = new Set(this.suivi?.en_cours.map((p) => p.id + p.joueur)), s = await api.suivi();
      this.suivi = s; this.#date(); this.panne = '';
      for (const p of s.en_cours) avant.delete(p.id + p.joueur);
      if (avant.size) { const p = await api.paris(this.saison); if (p.saison === this.saison) { const connus = new Set(this.paris.map(cle)); this.brut = p; this.annonces = [...this.annonces, ...this.paris.filter((o) => !connus.has(cle(o))).map((pari) => ({ cle: cle(pari), pari }))].slice(-3); } }
    } catch (x) { this.#refuser(x); }
  }
  /** Les scores : une lecture a part, une panne ici n'empeche rien d'autre. */
  async suivreDirect() { try { this.direct = await api.direct(); } catch { /* le dernier etat reste affiche */ } }
  #date() { this.#recu = performance.now(); this.ecoule = 0; }
  tic() { this.ecoule = performance.now() - this.#recu; }
  #refuser(x) { if (x.statut === 401) this.sortir(false); else this.panne = x.message; }
  /** En arrivant : ce que le serveur savait, puis la base, sans rien faire attendre. */
  async entrer(s) {
    this.demo = s.demo; this.nom = s.nom ?? ''; this.superviseur = !!s.superviseur; this.acces = 'attente';
    const perime = await this.charger(this.saison, 1);
    if (this.brut) this.acces = 'dedans'; else if (this.panne) this.acces = 'panne';
    if (perime) { this.relit = true; await this.charger(null); this.relit = false; } // sans saison : la suivante a pu commencer
  }
  async sortir(prevenir = true) { if (prevenir) await api.deconnecter().catch(() => {}); this.brut = null; this.suivi = null; this.direct = null; this.fiche = null; this.annonces = []; this.f = vides(); this.acces = 'dehors'; }

  /** Chaque choix laisse une trace : le bouton retour le defait. */
  aller(f) { this.f = { ...vides(), ...f }; try { history.pushState($state.snapshot(this.f), ''); } catch { /* cadre sans historique */ } }
  basculerUnites() { this.unites = !this.unites; garder('unites', this.unites ? '1' : '0'); }
  /** Les n derniers jours, aujourd'hui compris. */
  derniers(n) { const b = jourDe(this.maintenant); return [b - n + 1, b]; }
  /** Une periode est-elle « les n derniers jours » ? */
  dernierJours(p) { return [7, 30, 90].find((n) => this.derniers(n)[0] === p[0] && this.derniers(n)[1] === p[1]) ?? null; }
}
export { filtrer };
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
