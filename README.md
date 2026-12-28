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

Une règle : **un écran, une chose ; le détail s'ouvre si on le demande**. Cinq
portes (Saison, En jeu, À venir, Direct, Plus). Pas de panneau de filtres : on
touche une ligne pour descendre d'un cran, « retour » remonte. **Sur la base fictive
seulement** : le serveur refuse de démarrer sur la vraie base tant que la connexion
aux vrais comptes n'est pas écrite. Le site Streamlit reste celui en service.

```bash
pip install -r web/requirements.txt
(cd web/client && npm install && npm run build)
TENNETVIZ_DEMO=1 uvicorn web.serveur.app:app --port 8700   # puis « demo » / « demo »
```

- `web/serveur/` : FastAPI. `donnees.py` range ce que donnent `data.py`,
  `calculs.py`, `regles.py`, `occasions.py`, `live_data.py` et `paris_live.py`, sans
  charger Streamlit (`memoire.py` en prend le relais).
- `web/client/` : Svelte. Les paris d'une saison arrivent en une fois ; les filtres,
  les regroupements et les fourchettes se calculent dans le navigateur
  (`src/lib/calculs.js`). `tests/test_calculs.py` compare chaque chiffre à `calculs.py`.
- Couleurs, dans `src/style.css` : vert gagné, rouge perdu, et rien d'autre en vert ;
  bleu, rose, violet pour ATP, WTA, doubles. Pas de cadre : l'espace sépare. Un test
  compte ce que montre le premier écran, pour qu'il reste calme.
- « Masquer les euros » les retire de l'**écran**, pas de la réponse du serveur :
  c'est fait pour montrer son site, pas pour donner un accès à quelqu'un.
- Pas encore repris du site d'origine : le carnet d'ordres OrbitX (« Monitoring
  WS_odds »), l'exploration libre et le bilan de collecte.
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
