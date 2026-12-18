# Hausarztpraxis Schäfer & Stocker

Proposition graphique entièrement en allemand. Cinq pages principales et trois pages légales, générées par Python, Jinja2 et PyYAML. Le déploiement utilise désormais SFTP Strato, configuré dans `.env` ; instructions dans `deploy/README.md`. L’aperçu existant sur https://praxis.htpweb.fr/ reste distinct tant que la migration n’a pas été publiée.

## Lancer

Depuis ce dossier, avec Python 3.10 ou plus récent :

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
./start.sh
```

Ouvrir **http://localhost:8000**. Arrêter le serveur avec Ctrl+C. Le dossier `dist/` est autonome, sans Python côté serveur. Servir à la racine du domaine (chemins `/assets/`).

`./start.sh` régénère le site à chaque lancement. Pour utiliser un autre port :
`./start.sh 8080`. Le script fonctionne aussi depuis un autre dossier.

Commande de génération : `.venv/bin/python generator/build.py`.

## Contenu et structure

- `generator/build.py` : génération hors ligne, validation des horaires et liens de services.
- `templates/` : socle partagé `base.html`, accueil, pages de contenu, pages légales, sections réutilisables et sitemap ; auto-échappement activé.
- `content/practice.yaml` : coordonnées, hero, services patients, transports, urgences.
- `content/team.yaml` : liste des médecins, spécialités et portraits facultatifs.
- `content/services.yaml` : prestations regroupées, consultables sans JavaScript.
- `content/opening_hours.yaml` : plages multiples et fermetures avec remplaçants.
- `content/announcements.yaml` : annonces, dates de début et fin facultatives.
- `content/navigation.yaml`, `seo.yaml`, `ui.yaml` : navigation, métadonnées, textes d’interface.
- `content/review.yaml` : sources, faits légaux relevés et points à confirmer.
- `assets/` : CSS, petit script de navigation, images et polices locales.
- `tests/` : reproductibilité, intégrité des liens et dates.
- `docs/` : aperçus et notes de conception.

Modifier les sources, puis régénérer. Ne pas modifier `dist/` directement.

## Dates et reproductibilité

Le fuseau est `Europe/Berlin`. Aucun appel implicite à l’heure courante : la date de référence figure dans `content/seo.yaml`, clé `build_date`. Les mêmes sources, dépendances et date produisent les mêmes fichiers. Les annonces sont filtrées à la génération ; les dates de fin sont inclusives. Une date ISO avec fuseau est convertie en heure de Berlin ; sans fuseau elle est interprétée à Berlin.

Pour préparer une nouvelle date :

```bash
.venv/bin/python generator/build.py --as-of 2026-12-01
```

Le site étant statique, il faut **régénérer** pour actualiser les annonces. Aucun statut « ouvert maintenant » potentiellement trompeur n’est affiché. Les fermetures présentes et futures sont affichées et inscrites dans les données structurées ; elles correspondent à des journées entières.

Exemple de structure (données fictives, à ne pas publier telles quelles) :

```yaml
closures:
  - title: Praxisurlaub
    start: '2027-01-04'
    end: '2027-01-08'
    text: Bitte beachten Sie unsere Vertretung.
    substitutes:
      - name: NOM CONFIRMÉ
        address: ADRESSE CONFIRMÉE
        phone: NUMÉRO CONFIRMÉ
        phone_uri: 'tel:+49...'
```

Pour les annonces, utiliser `start: null` et `end: null` pour un affichage permanent, ou des dates ISO. La liste `items` peut être vide.

## Photos, services et mentions légales

Les informations proviennent des pages publiques du cabinet consultées le 03/11/2026 ; liste exacte dans `content/review.yaml`. Aucun portrait, logo ou visuel de ce site n’a été copié.

**Les photos authentiques restent à fournir avec leurs droits d’utilisation.** Le hero contient un paysage de forêt provisoire, explicitement légendé. Les portraits sont des emplacements avec initiales. Pour les remplacer, déposer des WebP optimisés dans `assets/images/`, renseigner `portrait` et `portrait_alt` pour chaque médecin, et les champs `hero.image`, `image_small` (version 700 px), `image_alt`, `image_caption`. Respecter le ratio des portraits (500 × 600) ; ajuster les dimensions HTML du hero si nécessaire.

La réservation en ligne passe par arzt-direkt. Le champ `appointment_url` de `content/practice.yaml` configure le lien HTTPS utilisé sur l’accueil, dans le menu, les raccourcis mobiles et les pages de contact et de préparation de la visite. `appointment_url: null` désactive ces liens et utilise le lien vers les coordonnées sur l’accueil.

Pour les deux premiers `patient_services`, `url: null` utilise le téléphone. Une URL HTTPS du prestataire sécurisé peut être renseignée avec son libellé adapté dans `fallback_label`. Aucun formulaire de santé n’est développé. Les liens externes ne sont chargés qu’au clic.

L’Impressum est intégré localement à `/impressum/`, depuis la page publique du cabinet. Son contenu est conservé dans `content/impressum.yaml`. L’Impressum a ensuite été remanié avec le crédit HTP WEB fourni par le propriétaire du projet, un sommaire et les crédits des images réellement utilisées. Le texte initial est archivé dans `docs/archive/impressum-imported.yaml` ; les informations juridiques restent à valider. Datenschutz (`/datenschutz/`) et Barrierefreiheit (`/bfsg/`) sont également intégrées localement, avec leurs contenus YAML et une note distinguant les déclarations historiques du nouveau site. Les liens de navigation mènent aux pages locales ou au portail de réservation arzt-direkt. Les URL de provenance restent dans les YAML et les références juridiques sont conservées en texte. Les URL absolues des métadonnées SEO et les espaces de noms Schema.org/sitemap sont conservés conformément à leur usage. Leurs textes, notamment les références aux anciens formulaires, cookies et reCAPTCHA, ne sont pas réutilisables tels quels pour cette refonte. Faire valider les nouvelles mentions avant publication, ainsi que la déclaration d’accessibilité. Tous les points ouverts figurent dans `content/review.yaml`.

`seo.preview: true` produit `noindex, nofollow` et un robots.txt bloquant l’indexation. Après validation, passer à `false`, vérifier le domaine canonique et les URL légales. Le sitemap et les données structurées sont déjà générés. Aucun cookie ou traceur n’est ajouté. Les cartes de l’accueil et de la page contact chargent automatiquement les données de maps.ideesdesorties.eu. Les futurs journaux d’accès Nginx dépendront de la configuration d’hébergement.

## Vérification

```bash
.venv/bin/python -m unittest discover -s tests -v
```

Pour les contrôles navigateur facultatifs : installer `requirements-dev.txt`, puis `.venv/bin/python -m playwright install chromium`. Démarrer le serveur local et lancer `.venv/bin/python tests/browser_check.py`. Pour utiliser un Chromium existant : `PRAXIS_BROWSER=/chemin/vers/chrome .venv/bin/python tests/browser_check.py`.

Les aperçus sont enregistrés dans `docs/preview-desktop.png` et `docs/preview-mobile.png`. Les contrôles portent sur sept largeurs (320–1920 px), les débordements, le menu mobile, Échap, les prestations au clavier, l’absence d’erreur JavaScript et de requêtes tierces autres que le service cartographique. Cela ne constitue pas une certification WCAG ; audit humain avec lecteurs d’écran à prévoir avant publication.

## Préparation de la visite et accès mobile

`content/visit.yaml` contient la rubrique « Ihr Besuch bei uns » : prise de contact, préparation des questions et accès à l’entrée. Les conditions d’admission, consultations sans rendez-vous, documents obligatoires et accessibilité physique restent à confirmer ; aucune réponse n’est inventée.

Sur mobile et tablette, les raccourcis sous l’en-tête donnent accès à la réservation en ligne, au téléphone, aux horaires et à l’accès au cabinet. Ils fonctionnent aussi depuis les pages légales. Le paysage provisoire est masqué sur smartphone ; réévaluer ce choix lors de l’intégration des photos authentiques.

Les informations permanentes HZV et vaccination figurent dans `content/services.yaml`. `announcements.yaml` est prêt pour les actualités datées ; sa section est masquée lorsque la liste est vide. Les fermetures configurées apparaissent avant le hero. Aucun nouvel avis daté n’a été inventé.

## Architecture multipage

- `/` : accueil court, horaires, téléphone, annonces et aperçus.
- `/praxis/` : présentation des médecins et emplacements photo.
- `/leistungen/` : prestations détaillées, HZV et vaccination.
- `/ihr-besuch/` : préparation de la visite et informations patients.
- `/kontakt/` : coordonnées, horaires et accès.
- `/impressum/`, `/datenschutz/`, `/bfsg/` : textes légaux importés.

`content/pages.yaml` définit les introductions, descriptions SEO, sections et liens de suite des quatre pages de contenu. `content/navigation.yaml` définit la navigation partagée. La page active est indiquée avec `aria-current`. Le sitemap comprend les huit pages. Les photos restent à intégrer ultérieurement.

Contrôle navigateur de l’ensemble du site (démarre et arrête son propre serveur temporaire) : `.venv/bin/python tests/browser_pages.py`. Utiliser `PRAXIS_BROWSER` pour indiquer un exécutable Chromium existant. Les contrôles axe facultatifs nécessitent `PRAXIS_AXE` pointant vers une copie locale d’axe-core ; rien n’est intégré dans les pages livrées.

## Remplacer les photos générées

La photo principale de l’accueil a été remplacée par la photo fournie `477A9683.JPG`, retouchée pour équilibrer la lumière et les couleurs. Ses exports se trouvent dans `assets/images/waiting-room.webp` et `assets/images/waiting-room-small.webp`. Le prompt et le fichier retouché sont référencés dans `docs/IMAGE-PROMPTS.md`.

Quatre illustrations photographiques ont été créées avec l’outil intégré image_gen : accueil, salle d’attente, salle de consultation et entrée. Elles sont explicitement identifiées comme fictives sur le site. Aucun portrait de médecin n’a été généré.

- Fichiers web : `assets/images/generated/{reception,waiting-room,consultation,entrance}.webp` (1536 × 1024) et variantes `-small.webp` (768 × 512).
- Originaux PNG : `output/imagegen/`.
- Prompts exacts : `docs/IMAGE-PROMPTS.md`.
- Accueil : chemins, légende, dimensions et texte alternatif dans `content/practice.yaml`, bloc `hero`.
- Galerie et entrée : `content/photos.yaml`.
- Image de partage : `content/seo.yaml`, champ `og_image`.

Pour les remplacer, fournir les deux tailles WebP aux mêmes chemins, ou modifier les chemins YAML. Adapter les textes alternatifs, légendes et dimensions aux photos réelles, puis régénérer. Le paysage précédent reste conservé dans les sources mais n’est plus utilisé. Sur smartphone, le grand visuel du hero reste masqué pour préserver l’accès rapide aux horaires ; la galerie et l’entrée sont visibles sur tous les écrans.

## Datenschutz remaniée

`content/datenschutz.yaml` décrit désormais le site statique actuel : ressources locales, absence de traceurs, cookies applicatifs et formulaires, ainsi que la carte externe chargée automatiquement. La mise en page structurée avec sommaire est partagée avec l’Impressum via `templates/legal_structured.html`.

Le contenu est une **proposition à valider**, pas une déclaration finale du futur hébergement. `status: draft` maintient l’avertissement même si `seo.preview` devient faux. Il faut compléter l’identité du prestataire contractuel (OVH envisagé ne suffit pas à identifier le contrat), la configuration réelle des journaux et leurs durées, les services e-mail/maintenance, les éventuels transferts, les bases juridiques et le contact du délégué à la protection des données si applicable. L’ancien texte est conservé dans `docs/archive/datenschutz-imported.yaml`.

## Page d’accessibilité

`content/bfsg.yaml` décrit désormais les contrôles réellement effectués sur la nouvelle version : tests automatisés, vérifications ciblées au clavier et limites des vérifications. L’ancienne affirmation de conformité BFSG et le contact de l’ancien prestataire sont retirés ; le signalement utilise les coordonnées du cabinet. L’ancien contenu est archivé dans `docs/archive/bfsg-imported.yaml`. Le sommaire utilise le même template structuré que les autres pages légales. Les audits manuels complets, lecteurs d’écran, zoom et appareils physiques restent à réaliser. Mettre à jour le contenu après ces vérifications, sans déduire une conformité complète des seuls tests automatisés.

## Carte du cabinet

Les pages `/` et `/kontakt/` utilisent MapLibre GL JS 5.13.0 (bibliothèque, CSS, worker et licence fournis localement dans `assets/vendor/maplibre/`) et le fond `https://maps.ideesdesorties.eu/styles/normal-v3/style.json`, identique à Idées de sorties en Alsace. Les attributions du style sont conservées. La carte est chargée automatiquement avec un zoom initial de 13 pour montrer le quartier ; l’adresse et les indications restent disponibles sans JavaScript ou en cas d’échec réseau.

Les coordonnées dans `content/practice.yaml` correspondent au point OpenStreetMap du cabinet (nœud 14321238278), vérifié via Nominatim. Aucun géocodage n’est effectué dans le navigateur. Les informations techniques du service sont décrites dans la proposition de Datenschutz. Le fond externe nécessite que maps.ideesdesorties.eu reste disponible et autorise les requêtes CORS.
