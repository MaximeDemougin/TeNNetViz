// Les gestes du telephone. Une regle : dans le doute, le defilement gagne. Un geste
// n'est pris que s'il part franchement de cote, ou vers le bas tout en haut de page.
export const tactile = matchMedia('(pointer: coarse)').matches;
/** Une petite secousse, la ou le telephone sait le faire. */
export const coup = (ms = 9) => { try { navigator.vibrate?.(ms); } catch { /* tant pis */ } };
export const SEUIL = 74, TIRE = 62;

/** Ce qui defile deja de cote garde son geste ; un graphique et un curseur aussi. */
function pris(cible, racine) {
  for (let x = cible; x && x !== racine; x = x.parentElement) {
    if (x.matches?.('[data-geste], input')) return true;
    if (x.scrollWidth > x.clientWidth + 2 && /auto|scroll/.test(getComputedStyle(x).overflowX)) return true;
  }
  return false;
}
/** Ou en est le geste : de cote (`dx`), vers le bas (`dy`). */
export class Geste { dx = $state(0); dy = $state(0); tenu = $state(false); }
/** `peut(sens)` : y a-t-il quelque chose de ce cote ? `passer(sens)` : y aller.
    `haut()` : est-on tout en haut ? `tirer(assez)` : on vient de lacher vers le bas. */
export const gestes = (g, { peut = null, passer = null, haut = null, tirer = null, frein = 1 }) => (el) => {
  let d = null, passe = false;
  const finir = () => { d = null; passe = false; g.tenu = false; g.dx = 0; g.dy = 0; };
  const debut = (e) => {
    d = null; if (e.touches.length !== 1) return;
    const p = e.touches[0], bord = p.clientX < 22 || p.clientX > innerWidth - 22; // le bord est au telephone : retour, apps
    d = { x: p.clientX, y: p.clientY, t: e.timeStamp, sens: '', cote: !!passer && !bord && !pris(e.target, el), haut: !!tirer && haut(e) };
  };
  const bouge = (e) => {
    if (!d) return;
    const p = e.touches[0], dx = p.clientX - d.x, dy = p.clientY - d.y, X = Math.abs(dx), Y = Math.abs(dy);
    if (!d.sens) {
      // Safari tranche au premier pixel. Tout en haut, vers le bas, il n'y a rien a faire defiler : on le retient tout de suite.
      if (Math.max(X, Y) < 8) { if (d.haut && dy > 0 && Y > X && e.cancelable) e.preventDefault(); return; }
      if (d.cote && X > Y * 1.6) d.sens = 'x'; else if (d.haut && dy > 0 && Y > X * 1.3) d.sens = 'y'; else { d = null; return; }
    }
    if (!e.cancelable) return finir(); // la page defile deja : elle garde la main
    e.preventDefault(); g.tenu = true;
    if (d.sens === 'x') g.dx = peut(dx < 0 ? 1 : -1) ? dx : dx * 0.18; else g.dy = Math.max(0, dy) * frein;
    const assez = d.sens === 'x' ? Math.abs(g.dx) > SEUIL : g.dy > TIRE;
    if (assez !== passe) { passe = assez; if (assez) coup(); }
  };
  const fin = (e) => {
    if (!d?.sens) { d = null; return; }
    const vite = Math.abs(d.sens === 'x' ? g.dx : g.dy) / Math.max(1, e.timeStamp - d.t), { sens } = d, dx = g.dx, dy = g.dy; finir();
    if (e.type === 'touchcancel') return;
    if (sens === 'x') { const s = dx < 0 ? 1 : -1; if (peut(s) && (Math.abs(dx) > SEUIL || (Math.abs(dx) > 34 && vite > 0.45))) passer(s, dx); } else tirer(dy > TIRE || (dy > 40 && vite > 0.8));
  };
  // Au navigateur le vertical et le zoom, a nous le reste. Pas d'overscroll-behavior ici :
  // dans un cadre, il empecherait la page d'autour de defiler.
  if (passer) el.style.touchAction = 'pan-y pinch-zoom';
  el.addEventListener('touchstart', debut, { passive: true }); el.addEventListener('touchmove', bouge, { passive: false }); el.addEventListener('touchend', fin); el.addEventListener('touchcancel', fin);
  return () => { el.style.touchAction = ''; el.removeEventListener('touchstart', debut); el.removeEventListener('touchmove', bouge); el.removeEventListener('touchend', fin); el.removeEventListener('touchcancel', fin); };
};
