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
```

Puis, dans ce fichier : l'adresse de la base, les comptes admis, et la commande
qui envoie les emails.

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

Et un email d'essai pour chaque compte admis, à voir arriver pour de bon. **Sans
email, personne n'entre** :

```bash
(set -a; . ~/.config/tennet/site.env; set +a; .venv/bin/python -m web.compte essai 1)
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

Avec les protections décrites plus bas, c'est `nginx-site.conf` qu'on y inclut.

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

## Passer aux codes par email (site déjà en service avant le 29/12/2026)

Dans cet ordre, pour ne jamais rester dehors :

1. ajouter `TENNETVIZ_COURRIEL` et `TENNETPY` à `site.env` (voir l'exemple) ;
   `TENNETVIZ_SECRET` ne sert plus ;
2. mettre à jour le code **sans relancer** le service ;
3. `web.verifier`, puis `web.compte essai` pour chaque compte : les emails
   arrivent, et pas dans les indésirables ;
4. relancer. Tout le monde est déconnecté, et rentre par un code reçu par email.

Retour arrière : `git checkout 608c05f`, reconstruire, relancer. Les anciens mots
de passe marchent de nouveau, rien n'a changé en base.

## Qui entre, et comment

- **Appareil inconnu** : un code à six chiffres, envoyé à l'adresse du compte
  (`FootNet.Users.email`). Dix minutes, cinq essais, une seule fois, et seulement
  dans le navigateur qui l'a demandé.
- **Appareil déjà venu** : le mot de passe suffit, pendant six mois.
- **Mot de passe oublié** : un code, puis « Mon compte ». Dans le quart d'heure
  qui suit un code, l'ancien n'est pas demandé.
- **Changer de mot de passe** déconnecte les autres appareils et prévient par email.
- Les mots de passe de l'ancien site (MD5 en base) n'ouvrent rien ici. Les
  nouveaux sont dans `~/.local/share/tennetviz/coffre.db`, passés par scrypt. Le
  site n'écrit toujours pas dans la base. Perdre ce fichier n'est pas grave :
  chacun rentre par un code.
- Une session dure 30 jours (`TENNETVIZ_SESSION_JOURS`).
- Huit essais ratés par minute et par adresse, trente par quart d'heure et par
  identifiant ; cinq codes par quart d'heure et vingt par jour et par compte.

## La page Supervision

Pour qui tient les comptes, et lui seul : `TENNETVIZ_SUPERVISEUR=1` dans
`site.env`, avec `TENNETVIZ_MACHINES` et `TENNETVIZ_CLE_SSH` (voir l'exemple). Sans
cela la page n'existe pour personne. Elle applique les règles de
`Prod/Utils/heartbeat.py`, les mêmes que les emails d'alerte. Les journaux se
choisissent dans une liste écrite dans `web/serveur/supervision.py` ; mots de
passe, jetons, cookies et adresses email y sont masqués avant de partir.

## Protéger la machine

Le robot tourne au même endroit : une attaque du site ne doit jamais le ralentir.

1. **Le service** (`tennetviz.service`) : un cœur au plus, une mémoire bornée, le
   premier arrêté si la machine en manque. Recopier l'unité, `daemon-reload`,
   relancer, puis vérifier que le plafond est bien appliqué :
   `cat /sys/fs/cgroup$(systemctl --user show -P ControlGroup tennetviz)/cpu.max`
   → `100000 100000`. Si le fichier manque, le processeur n'est pas délégué aux
   services utilisateur : le mettre en service système.
2. **nginx** : `sudo install -d -m 755 /var/cache/nginx` (absent sur Ubuntu, et `nginx -t`
   échoue sans lui), puis `nginx-limites.conf` dans `/etc/nginx/conf.d/tennetviz-limites.conf`,
   `nginx-site.conf` dans `/etc/nginx/snippets/tennetviz-site.conf`, et un `include`
   de ce dernier dans le bloc `server` du domaine, à la place de son
   `location / { … }`. `sudo nginx -t` avant de recharger.
3. **fail2ban** : `fail2ban.conf` dans `/etc/fail2ban/jail.d/tennetviz.conf`, puis
   `sudo fail2ban-client reload` et `sudo fail2ban-client status tennetviz` : il doit
   afficher `File list: /var/log/nginx/tennetviz.error.log`. S'il affiche `Journal matches`,
   il lit le mauvais journal et ne bloquera jamais personne.

Contrôle : la connexion marche, `curl -s -o /dev/null -w '%{http_code}' https://<domaine>/api/paris`
donne 401 et `/nimporte` 404 ; les autres sites de la machine répondent. Retour
arrière : l'ancien `location /`, retirer les trois fichiers, recharger.

Mesuré sur une copie locale, 200 adresses à la fois : 11 000 demandes par seconde
encaissées, dont presque aucune n'atteint Python ; une page demandée pendant
l'attaque arrive en 28 ms.

**Ce que cela n'arrête pas** : une attaque qui remplit la ligne avant d'atteindre la
machine. Elle se traite chez l'hébergeur (OVH a un anti-DDoS réseau) ou en mettant
le site ailleurs que sur la machine du robot, la seule vraie séparation.

## Bilan, dépôts et retraits

Le site relève chaque minute le solde écrit par le robot (`FootNet.Users.bankroll`) et y
repère les dépôts et les retraits. Le relevé, les corrections et les frais notés sont dans
`~/.local/share/tennetviz/caisse.db`, jamais dans la base. Les frais ne se
retrouvent nulle part ailleurs : `web/sauvegarde.py` en fait une copie, à lancer chaque nuit. Reprendre d'anciens soldes : `python -m web.caisse`.

## Emails en panne, téléphone volé

```bash
(set -a; . ~/.config/tennet/site.env; set +a; .venv/bin/python -m web.compte secours 1)      # un code, sans email
(set -a; . ~/.config/tennet/site.env; set +a; .venv/bin/python -m web.compte deconnecter 1)  # ferme tout
(set -a; . ~/.config/tennet/site.env; set +a; .venv/bin/python -m web.compte etat)
```
