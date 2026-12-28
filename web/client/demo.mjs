// La demonstration en UN fichier : le site construit, ses polices et des
// donnees fictives. Aucun serveur, aucun appel.
//   node demo.mjs donnees.json sortie.html
import { readFileSync, readdirSync, writeFileSync } from 'node:fs';

const [donnees, sortie] = process.argv.slice(2);
const lire = (f) => readFileSync(new URL(`dist/${f}`, import.meta.url));
const fichiers = readdirSync(new URL('dist/assets', import.meta.url));
const js = lire(`assets/${fichiers.find((f) => f.endsWith('.js'))}`).toString().replaceAll('</script', '<\\/script');
const css = lire(`assets/${fichiers.find((f) => f.endsWith('.css'))}`).toString()
  .replace(/url\(\/polices\/([\w-]+\.woff2)\)/g, (_, f) => `url(data:font/woff2;base64,${lire(`polices/${f}`).toString('base64')})`);
const brut = readFileSync(donnees, 'utf8').replaceAll('</', '<\\/');
writeFileSync(sortie, `<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>TeNNet, démonstration</title>
<meta name="claude:search" content="Démonstration d'un tableau de bord de suivi de paris de tennis, sur des joueurs et des montants inventés. On y parcourt la courbe d'une saison du doigt, on choisit une période ou une surface, on suit les paris en cours avec ce qu'ils risquent et peuvent rapporter, les scores set par set et les occasions à venir. Fond neutre, sombre ou clair ; bleu ATP, rose WTA, jaune doubles.">
<style>${css}</style></head><body><div id="app"></div>
<script>
  globalThis.__TENNET_DEMO__ = ${brut};
  { const r = document.documentElement, t = { dark: 'nuit', light: 'jour' }[r.dataset.theme]; if (t) r.dataset.theme = t; }
</script>
<script type="module">${js}</script></body></html>`);
