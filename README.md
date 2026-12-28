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

En construction : la connexion et l'accueil, **sur la base fictive seulement**.
Le serveur refuse de démarrer sur la vraie base tant que la connexion aux vrais
comptes n'est pas écrite. Le site Streamlit reste celui en service.

```bash
pip install -r web/requirements.txt
(cd web/client && npm install && npm run build)
TENNETVIZ_DEMO=1 uvicorn web.serveur.app:app --port 8700   # puis « demo » / « demo »
```

- `web/serveur/` : FastAPI. Il réutilise `data.py`, `calculs.py`, `regles.py` et
  `occasions.py` sans charger Streamlit (`memoire.py` en prend le relais). En mode
  « sans euros », les montants partent déjà divisés par leur mise : aucun euro ne
  quitte le serveur.
- `web/client/` : Svelte, des composants à nous. Deux règles, que les tests
  vérifient : **le fond est neutre et chaque couleur dit une chose** — bleu ATP, rose
  WTA, jaune doubles, vert gagné, rouge perdu (plus le bouton principal, vert) ; **le logo apparaît une fois par page** ; **rien n'est
  épais** (graisse 500 au plus, traits de 2 px au plus). Les couleurs
  sont dans `src/style.css`. `EssaiPolices.svelte` est provisoire : il part, avec
  deux des trois polices, dès que l'une est choisie.
- Deux affichages, au choix et retenus par le navigateur : **Complet**, et **Épuré**
  (un total, une courbe, trois listes, rien d'encadré).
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
