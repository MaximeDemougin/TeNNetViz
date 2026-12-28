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
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>TeNNet, tableau de bord</title>
<meta name="claude:search" content="Suivi de paris de tennis sur des joueurs, des cotes et des montants inventés. Un écran, une chose : le gain de la saison et sa courbe, puis on descend par compétition, surface, cote ou mois en touchant une ligne. Aussi : paris en jeu, opportunités à venir, matchs en direct, calendrier, joueurs, modèle, risque, santé des machines. Fond noir, menu à cinq entrées.">
<style>${css}</style></head><body><div id="app"></div>
<script>
  globalThis.__TENNET_DEMO__ = ${brut};
</script>
<script type="module">${js}</script></body></html>`);
