// Ce que CE navigateur retient. Il peut refuser (navigation privee, page
// embarquee) : le site marche alors sans rien retenir.
export function lireGarde(cle) {
  try { return localStorage.getItem(cle); } catch { return null; }
}
export function garder(cle, valeur) {
  try { localStorage.setItem(cle, valeur); } catch { /* tant pis */ }
}
