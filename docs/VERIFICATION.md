# Vérification du 03/11/2026

- Génération Python réussie ; deux générations comparées octet par octet dans deux répertoires propres.
- Trois tests unitaires réussis : intégrité des ancres et ressources, reproductibilité, bornes de dates Europe/Berlin (y compris changement d’heure et fin de journée), validation HTTPS des liens de prestataires.
- Chromium headless : 320, 375, 390, 768, 1024, 1440 et 1920 px, aucun débordement horizontal.
- Menu mobile : ouverture, fermeture après sélection et touche Échap ; accordéons natifs ouverts au clavier.
- Aucun formulaire médical, iframe, erreur JavaScript ni requête tierce au chargement.
- axe-core 4.10.3 : aucune violation détectée pour les règles WCAG 2 A/AA, 2.1 AA et 2.2 AA testées, à 390 et 1440 px. Ce contrôle automatique ne certifie pas la conformité complète.
- Captures complètes ordinateur et mobile inspectées visuellement. Tailles des informations pratiques augmentées après la première inspection.
- Photos et polices servies localement. Image WebP responsive (700/1400 px), polices WOFF2 limitées aux caractères latins et signes usuels.

Limites : pas de mesure Lighthouse, pas de test manuel avec lecteur d’écran, ni Safari/iOS physique. Aucun déploiement. Portraits réels, photographie du cabinet, prestataires sécurisés et mentions juridiques restent à valider (voir content/review.yaml).

## Passage au site multipage

Huit pages générées et contrôlées dans Chromium, chacune à 320, 390, 768, 1024, 1440 et 1920 px : aucun débordement. Un H1 par page, URL canonique propre, page active dans la navigation. Liens et ancres de toutes les pages validés par les tests Python. Navigation mobile entre pages, raccourcis horaires/accès et ouverture du détail de prestation ciblé vérifiés. Aucune requête tierce ni erreur JavaScript. Aucun défaut détecté par les règles axe WCAG A/AA exécutées sur les huit pages. Captures de l’accueil et des quatre pages de contenu actualisées ; accueil ordinateur et contact mobile inspectés visuellement. Les limites d’audit manuel et d’appareils physiques mentionnées plus haut restent applicables.

## Impressum remanié

Crédit de réalisation remplacé par HTP WEB, 5 rue de Moder, Haguenau, selon les informations fournies par le propriétaire du projet. Aucun code postal, numéro d’entreprise ou contact de l’agence ajouté sans confirmation. Fournisseur du site médical maintenu : la structure du cabinet.

Présentation structurée avec sommaire interne, coordonnées utilisables et rubrique de réalisation distincte. Référence Envato retirée au profit de la provenance réelle des images générées et des polices. Ancien texte intégral archivé dans `docs/archive/impressum-imported.yaml` ; longs paragraphes génériques de responsabilité non repris dans cette nouvelle proposition, sans prétendre trancher leur portée juridique.

Références consultées : § 5 DDG (https://www.gesetze-im-internet.de/ddg/__5.html), Landesärztekammer Baden-Württemberg / Rechtsgrundlagen (https://www.aerztekammer-bw.de/kammerrecht). La page reste un projet à faire valider ; représentation de la GbR et éventuels identifiants/registres restent à confirmer dans content/review.yaml.

## Datenschutz remaniée

La déclaration historique décrivant cookies, formulaires et reCAPTCHA a été remplacée par une proposition correspondant au code statique actuel, après lecture des templates/scripts et vérification navigateur de l’absence de requêtes tierces. Les opérations futures d’hébergement et les traitements e-mail non documentés sont explicitement marqués à compléter. Aucune durée de rétention, adresse de serveur ou identité de sous-traitant n’a été inventée. L’avertissement reste visible tant que status vaut draft.

Sources consultées le 03/11/2026 :
- Droits des personnes : https://www.baden-wuerttemberg.datenschutz.de/betroffenenrechte/
- Coordonnées de l’autorité : https://www.baden-wuerttemberg.datenschutz.de/kontakt-aufnehmen/
- Texte du RGPD : https://amtliche-handbuecher.bundesfinanzministerium.de/ao/2026/Datenschutz-Grundverordnung/inhalt.html

Tests de génération et de liens réussis. Contrôles navigateur des huit pages à six largeurs, règles axe A/AA, navigation mobile et absence de requêtes tierces réussis. La validation juridique de la déclaration finale et les contrôles sur l’hébergement effectif restent à réaliser.

## Page Barrierefreiheit adaptée

Remplacement de la déclaration de l’ancien site par un bilan daté des contrôles sur la nouvelle version. Aucun maintien des anciens défauts non constatés ni de l’ancienne affirmation de conformité BFSG. Contact de signalement : cabinet, par téléphone ou e-mail ; aucun envoi effectué. Limites explicitement décrites : lecteurs d’écran, audit clavier exhaustif, zoom et appareils physiques non testés. Principe de distinction entre outils automatiques et évaluation complète vérifié auprès du W3C : https://www.w3.org/WAI/test-evaluate/ .
