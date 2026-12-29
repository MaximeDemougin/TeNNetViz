# TeNNetViz

Le site de suivi de TeNNet : gains, paris en cours, matchs en direct, santé du
modèle et des collectes. Il **lit** la base et n'y écrit jamais.

## Les cinq entrées

| Entrée | La question | Les vues |
|---|---|---|
| Aujourd'hui | Où j'en suis, qu'est-ce qui est en jeu ? | une seule page |
| Paris | Lesquels, combien, pourquoi ? | En cours, Matchs à venir, Historique |
| Performance | Est-ce que ça marche, et avec quel risque ? | Courbe, Calendrier, Découpages, Joueurs, Risque, Modèle, Film |
| Direct | Que se passe-t-il sur le court ? | En cours, Matchs joués |
| Système | Est-ce que la machine tourne ? | Santé, Cotes OrbitX, Couverture OrbitX, Exploration libre |

La vue ouverte est dans l'adresse (`/performance?vue=risque`). Les anciennes
adresses (`/calibration`, `/bankroll`…) mènent à leur nouvelle place.

## Voir le site sans la base

```bash
TENNETVIZ_DEMO=1 streamlit run app.py                         # un circuit inventé, saison pleine
TENNETVIZ_DEMO=1 TENNETVIZ_DEMO_DEBUT=3 streamlit run app.py  # le premier jour d'une saison
```

Joueurs, tournois et paris y sont **fictifs**, et la barre du haut le dit en
permanence. C'est une variable d'environnement et non un bouton : des chiffres
inventés ne doivent pas pouvoir s'afficher en service à cause d'un clic.

Pour montrer les **vrais** résultats à quelqu'un, c'est « Affichage → Mode
présentation » : tout passe en unités, sans un euro, ni nom de compte, ni
bankroll, ni page technique.

## Où est quoi

- `app.py` : la connexion, la barre du haut, les adresses.
- `ecrans/` : une page par entrée ; elles aiguillent. **Ne pas renommer ce
  dossier `pages/`** : Streamlit le servirait avant `app.py`, donc sans connexion.
- `vues/` : une vue par fichier, avec sa fonction `afficher()`.
- `calculs.py`, `regles.py` : les calculs et les alertes, sans affichage.
- `affichage.py` : l'écriture des nombres. **Un montant passe toujours par
  `argent()`** ; un « € » écrit à la main échapperait au mode présentation.
- `apparence/` : couleurs (`jetons`), feuille de style, ce qui brille (`eclat`), composants,
  graphiques, et le court de nuit (`court.html` : connexion et film de la saison).
- `data.py`, `live_data.py`, `paris_live.py` : la lecture de la base.
- `demo/` : la base fictive.

## Le nouveau site, sans Streamlit (`web/`)

Le site d'origine (menu à gauche, cartes, courbe, tableaux) avec la densité d'un
site de scores : une liste serrée, et la fiche du match choisi à droite (elle glisse
par-dessus au téléphone). Dix entrées de menu, qui couvrent les treize pages
d'origine : le tableau croisé est dans Historique ; les cotes OrbitX, la collecte et
les joueurs mal trouvés sont des onglets d'Alertes. Les filtres du haut valent pour
toutes les pages d'analyse, « retour » défait le dernier. En service sur les vraies
données depuis le 29/12/2026 ; installation, mise à jour et retour arrière dans
[`web/MISE_EN_SERVICE.md`](web/MISE_EN_SERVICE.md). Le site Streamlit tourne encore à côté.

```bash
pip install -r web/requirements.txt
(cd web/client && npm install && npm run build)
TENNETVIZ_DEMO=1 uvicorn web.serveur.app:app --port 8700   # puis « demo » / « demo »
```

- `web/serveur/` : FastAPI. `donnees.py` range ce que donnent `data.py`,
  `calculs.py`, `regles.py`, `occasions.py`, `carnet.py`, `live_data.py` et `paris_live.py`, sans
  charger Streamlit (`memoire.py` en prend le relais).
- `web/client/` : Svelte. Les paris d'une saison arrivent en une fois ; les filtres,
  les regroupements et les fourchettes se calculent dans le navigateur
  (`src/lib/calculs.js`). `tests/test_calculs.py` compare chaque chiffre à `calculs.py`.
- Couleurs : toutes dans `src/style.css`, une par sens. Vert, ce que ça rapporte ; rouge, ce que
  ça coûte ; jaune, la mise ; bleu, l'attendu (le modèle, la marge, ce qui n'est pas joué) ;
  la balle, ce qui se joue. Cyan, rose et violet pour ATP, WTA et doubles.
  `web/tests/test_couleurs.py` mesure leurs écarts et leurs contrastes.
- Au repos, l'essentiel ; le reste vient au survol (`src/lib/bulle.svelte.js`) et, au doigt,
  à l'appui long. Une colonne `plus: true` d'un `Table` ne se voit pas : la bulle la dit, et le
  « + » de l'en-tête l'ouvre. Rien sous 15 px, et un nombre de textes plafonné par page :
  `test_une_page_reste_LISIBLE` le vérifie.
- « Paris en cours » et « Matchs à venir » sont en cartes (`Billet.svelte`), à l'ossature du
  site d'origine. Les quatre cartes de chiffres ne sont que sur le Dashboard ; ailleurs,
  trois chiffres au plus, sur une ligne (`Faits.svelte`). Police : Figtree (OFL).
- Filtres (`src/lib/filtre.svelte.js`) : circuits et période dans la barre ; le volet ajoute
  un joueur, un tournoi, des dates, des plages exactes de cote, de marge et de mise. On
  compare au chiffre affiché. « En cours » et « À venir » ont chacune leur jeu.
- Le cône de la courbe est `bande_du_hasard` : si le modèle voit juste, on y est neuf fois sur dix.
  Caché par défaut ; le navigateur retient le choix.
- Au téléphone (`src/lib/gestes.svelte.js`) : glisser de côté change de page (de pari, dans une
  fiche), tirer vers le bas relit, l'appui long montre le détail, retoucher l'onglet ouvert
  remonte. Dans le doute, le défilement gagne : un graphique, une rangée qui défile, le bord de
  l'écran et un geste en biais ne changent jamais de page. Les tests glissent un doigt sur les
  dix pages.
- S'installe sur l'écran d'accueil (`public/manifest.webmanifest`) : plein écran, et quatre
  raccourcis à l'appui long sur l'icône (Android).
- Une fiche raconte le match (`web/serveur/match.py`) : les stats relevées avec le résultat
  (`men_matchs`, `women_matchs`, `double_matchs`) et, si la collecte du direct l'a suivi, ses
  points (`live_points`, retrouvés par `live_matches.ID_MATCH`). Un joueur qu'on ne reconnaît
  pas à coup sûr, ou des points qui ne mènent pas au score : rien ne s'affiche. Un point
  manqué se montre manquant.
- Émojis (`src/lib/emojis.js`) : ceux du site d'origine, un par sens. Ils passent par le
  style, donc ni l'export ni la copie ne les voient.
- Un pari en cours qui se règle s'annonce à l'écran (`Annonces.svelte`), une fois.
- Entrer (`web/serveur/acces.py`) : un code par email sur un appareil inconnu, le mot de
  passe seul là où l'on est déjà venu. Mots de passe, appareils et sessions sont dans un
  fichier à part (`coffre.py`) ; `web/tests/test_compte.py` essaie d'entrer sans en avoir
  le droit. Les emails partent par une commande à régler (`courriel.py`).
- Vraie base : les comptes de l'ancien site, en lecture seule (la session MySQL refuse
  d'écrire). `python -m web.verifier` dit si tout se lit, sans rien montrer de confidentiel.
  `web/tests/test_vraie_base.py` rejoue tout sur un MySQL jetable rempli de paris inventés,
  et compare à la démonstration, ligne à ligne.
- « Masquer les euros » les retire de l'**écran**, pas de la réponse du serveur :
  c'est fait pour montrer son site, pas pour donner un accès à quelqu'un.
- Non repris : la page « Exploration » (PyGWalker), remplacée par le tableau croisé et
  l'export en CSV.
- Démonstration en un fichier : `python -m web.demo d.json`, puis
  `node web/client/demo.mjs d.json demo.html`.
- `python -m pytest web/tests -q`, dans un environnement **sans** Streamlit.

## Tests

```bash
python -m pytest tests -q                         # tout
python -m pytest tests -q --ignore=tests/test_navigateur.py --ignore=tests/test_navigateur_site.py
```

Aucun test ne touche la base. Les deux fichiers `test_navigateur*` lancent un
vrai navigateur (Chrome ou Chromium) et se sautent s'il n'y en a pas.

`requirements.txt` laisse Streamlit libre jusqu'à la 2.0 : le site en ligne peut
tourner sur une version plus récente que celle du verrou (1.52.2). Vérifier un
changement de mise en page sur les deux ; la refonte l'a été sur 1.52.2 et 1.69.
