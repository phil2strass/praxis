# Déploiement Strato par SFTP

Le script `./deploy.sh` utilise désormais Strato, sans accès root, sudo, SCP ni
configuration Apache. Les anciens fichiers OVH sont archivés dans
`docs/archive/ovh/` et ne sont plus exécutés.

## Configuration locale

Installer les dépendances de déploiement :

```bash
.venv/bin/pip install -r requirements-deploy.txt
```

Un fichier `.env` local est préparé à la racine. Il est exclu de Git et ses
permissions sont limitées au propriétaire. `.env.example` sert de modèle.

- `PRAXIS_SFTP_HOST` : `5021934900.ssh.w2.strato.hosting`.
- `PRAXIS_SFTP_PORT` : `22`.
- `PRAXIS_SFTP_USER` : `su941458`.
- `PRAXIS_SFTP_PASSWORD` : saisir le mot de passe SFTP.
- `PRAXIS_SFTP_DIR` : dossier distant associé au domaine dans Strato.
  Aucun dossier n’est choisi par défaut. `/` désigne la racine du compte SFTP :
  ne l’utiliser que si elle correspond bien au site.

Les valeurs sont lues littéralement : `$`, `#`, `=` et les accents sont conservés.
Les guillemets simples ou doubles entourant toute une valeur sont retirés.
Utiliser des guillemets si le mot de passe commence ou finit par des espaces.
Ne pas charger ce fichier avec `source` : ce n’est pas un script shell.
Les variables d’environnement ont priorité sur `.env`.

La clé ED25519 observée lors de la première connexion au serveur est enregistrée
dans `deploy/strato_known_hosts`. Une clé inconnue ou différente est refusée.
Après un changement de serveur ou une rotation de clé, vérifier la nouvelle clé
auprès de l’hébergeur avant de modifier ce fichier. Les clés SSH habituelles du
compte local sont également chargées. Le mot de passe n’est jamais inscrit dans
les commandes ni dans les fichiers envoyés.

## Commandes

```bash
./deploy.sh --check  # Tests et génération uniquement, sans connexion ni lecture du mot de passe
./deploy.sh          # Tests, génération neuve, sauvegarde et transfert SFTP
```

`PRAXIS_PYTHON` permet de choisir Python (défaut : `.venv/bin/python`).
Seul le résultat d’une génération dans un dossier temporaire neuf est envoyé.
Les sources, `.env`, dépendances et sauvegardes restent en local.

## Vérification et sauvegarde

Le script crée le dossier cible s’il manque et que son dossier parent existe. Un verrou distant
`.praxis-deploy-lock` empêche deux déploiements simultanés avec ce script.
Les fichiers remplacés sont sauvegardés localement dans
`output/deploy-backups/<date-identifiant>/site/`. Un `manifest.json` enregistre
les fichiers présents avant le transfert et ceux qui ont été activés.

Tous les nouveaux fichiers sont d’abord transférés sous des noms temporaires et
relus par SFTP pour vérifier leur SHA-256. Ils sont ensuite renommés avec
l’extension OpenSSH `posix-rename`, ressources d’abord, pages ensuite et accueil
en dernier. Chaque fichier activé est de nouveau vérifié. Cette extension doit
être prise en charge par le serveur ; en cas de refus, le script s’arrête.
Les fichiers étrangers au site ne sont pas supprimés.

Le remplacement est atomique **par fichier**, pas pour le site entier. Une panne
pendant l’activation peut laisser une version partiellement mise à jour ; le
script signale l’échec, garde les sauvegardes et indique les fichiers activés dans
le manifeste. Relancer après correction ou restaurer par SFTP les fichiers de
`site/` vers le même dossier distant. Pour un retour arrière complet, retirer
également les fichiers activés dont `existed` vaut `false` dans le manifeste.
Les répertoires créés peuvent rester vides. Un verrou résiduel ne doit être retiré
qu’après vérification de l’absence d’un autre déploiement en cours.

La vérification porte sur les fichiers SFTP. Elle ne vérifie pas encore le domaine
public : le domaine final et son association au dossier Strato restent à confirmer.
`content/seo.yaml` conserve donc son URL actuelle et le mode aperçu `noindex`.
Le script ne modifie ni le DNS, ni les certificats, ni le site existant chez OVH.
