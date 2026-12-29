# Mettre le nouveau site en service, sur les vraies données

Le site se branche là où tourne la base, derrière le nginx déjà en place. Il ne
fait que lire : MySQL refuse toute écriture à ses connexions, coupe ses requêtes
à 30 s, et le service passe après le reste de la machine. L'ancien site
Streamlit continue de tourner à côté, sans changement.

Chaque étape s'arrête à la première erreur (`|| exit 1` dans un script).

## 1. Le code

```bash
git clone --branch claude/relaxed-planck-bssaz7 https://github.com/MaximeDemougin/TeNNetViz.git ~/tennetviz
cd ~/tennetviz
python3.12 -m venv .venv && .venv/bin/pip install -r web/requirements.txt
(cd web/client && npm ci && npm run build)
```

Un environnement Python à part : celui de la production n'est pas touché. Sans
Node sur la machine, construire ailleurs et copier `web/client/dist`.

## 2. Les réglages

```bash
install -d -m 700 ~/.config/tennet
install -m 600 web/deploiement/site.env.exemple ~/.config/tennet/site.env
sed -i "s|^TENNETVIZ_SECRET=.*|TENNETVIZ_SECRET=$(openssl rand -hex 32)|" ~/.config/tennet/site.env
```

Puis, dans ce fichier : l'adresse de la base, et les comptes admis.

De préférence un compte MySQL qui ne sait que lire :

```sql
CREATE USER 'tennetviz'@'localhost' IDENTIFIED BY '…';
GRANT SELECT ON TeNNet.* TO 'tennetviz'@'localhost';
GRANT SELECT ON TeNNet_test.* TO 'tennetviz'@'localhost';
GRANT SELECT ON FootNet.Users TO 'tennetviz'@'localhost';
```

## 3. Le contrôle, avant d'ouvrir

```bash
(set -a; . ~/.config/tennet/site.env; set +a; .venv/bin/python -m web.verifier 1)
```

Une ligne par page : lue ou non, en combien de temps, combien de lignes. Ni
montant, ni nom, ni adresse : la sortie se copie sans risque. S'il reste un
« NON », ne pas continuer.

Puis comparer à l'ancien site, pour la même saison : nombre de paris, mises, gains.

## 4. Le service

```bash
install -D -m 644 web/deploiement/tennetviz.service ~/.config/systemd/user/tennetviz.service
systemctl --user daemon-reload && systemctl --user enable --now tennetviz
loginctl enable-linger "$USER"          # pour survivre à la déconnexion
curl -s http://127.0.0.1:8700/api/session   # {"connecte":false,"nom":null,"demo":false}
```

`"demo":false` : c'est bien la vraie base.

## 5. L'adresse

**Un domaine à soi** : `TENNETVIZ_CHEMIN=/` dans les réglages, et un bloc `server`
nginx à son nom, avec le même contenu que `nginx.conf` mais `location / {`, et
son certificat (`certbot --nginx -d <domaine>`).

**Un sous-dossier d'une adresse déjà en service** : coller `web/deploiement/nginx.conf` dans le bloc `server` en 443, avant
`location / {`, après avoir copié le fichier d'origine. Puis `sudo nginx -t`
et `sudo systemctl reload nginx`. Le site est à `https://<serveur>/tennet/`.

Jamais sans HTTPS : le mot de passe passerait en clair.

## Retour arrière

Retirer les deux blocs nginx et recharger, puis
`systemctl --user disable --now tennetviz`. Rien n'a été écrit en base.

## Mettre à jour

```bash
cd ~/tennetviz && git pull --ff-only && .venv/bin/pip install -q -r web/requirements.txt \
  && (cd web/client && npm ci && npm run build) && systemctl --user restart tennetviz
```

## Ce qu'il faut savoir

- Mêmes identifiants que l'ancien site. En base, les mots de passe sont en MD5
  sans sel : sans danger tant que personne ne lit la table, faible sinon. D'où
  un mot de passe long, et `TENNETVIZ_COMPTES`.
- Huit essais ratés par minute et par adresse, trente par quart d'heure et par
  identifiant ; au-delà, on attend.
- Une session dure 30 jours (`TENNETVIZ_SESSION_JOURS`). Changer le mot de passe
  en base la ferme en cinq minutes au plus.
