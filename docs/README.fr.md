[English](../README.md) · Français

# Moulinex pour Home Assistant

Intégration personnalisée pour les robots Companion et les Cookeo Wi-Fi, basée sur
[aiomoulinex](https://github.com/piitaya/python-moulinex).

Le **i-Companion Touch / Touch Pro** (`APPLIANCE_1091`) a été testé pour
l’authentification, la connexion au cloud et la réception d’un état de maintien
au chaud. Les autres modes restent à valider sur un cycle réel.

L’intégration propose une carte de suivi, des événements pour les
automatisations, une fin de phase estimée et un blueprint de notification. Ces
améliorations s’inspirent des intégrations
[Thermomix](https://github.com/surfingbytes/thermomix-ha) et
[Cookeo](https://github.com/piitaya/ha-cookeo). Voir les
[références et choix de conception](inspirations.md).

L’intégration inclut le logo et l’icône Moulinex dans Home Assistant,
avec les variantes haute résolution et un logo pour le thème sombre.
Après la mise à jour, redémarrer Home Assistant et actualiser la page si
l’ancienne icône reste en cache. [Source des visuels](branding.md).

## Installation

Sur Home Assistant 2026.11+, ouvrir **Paramètres → Marketplace**, ajouter
`https://github.com/pierrec18/ha-moulinex` comme dépôt personnalisé de type
**Intégration**, puis installer et redémarrer. Le dépôt n’est pas encore dans
le catalogue par défaut. La carte et le blueprint sont à installer séparément :
le Marketplace ne copie que `custom_components/moulinex`.

La carte et le blueprint peuvent être téléchargés depuis la
[release v0.2.2](https://github.com/pierrec18/ha-moulinex/releases/tag/v0.2.2).
Le projet cible Home Assistant 2026.11.3 ; les versions antérieures et HACS
ne sont pas validés.

Pour déléguer l’installation, voir le [guide OpenClaw](openclaw-install.fr.md).

## Installation manuelle

Version cible et testée : **Home Assistant 2026.11.3**, Python 3.14.

1. Copier le dossier `custom_components/moulinex` dans le dossier de configuration
   de Home Assistant, pour obtenir `/config/custom_components/moulinex/manifest.json`.
   Télécharger `moulinex-0.2.2.zip` dans les
   [releases GitHub](https://github.com/pierrec18/ha-moulinex/releases/tag/v0.2.2).
   L’archive contient cette arborescence : l’extraire dans
   le dossier de configuration de Home Assistant.
2. Redémarrer Home Assistant.
3. Ouvrir **Paramètres → Appareils et services → Ajouter une intégration → Moulinex**.
4. Renseigner les identifiants de l’application Moulinex et sélectionner
   **Moulinex (FR)** pour un compte français.

Le robot doit déjà être associé à ce compte dans l’application Moulinex.
Il est découvert même s’il est éteint ; les valeurs de cuisson apparaissent
lorsqu’il est allumé, connecté au Wi-Fi et transmet un état.

Le `.env` sert uniquement au script de test local. Ne pas le copier dans Home
Assistant. L’intégration demande les identifiants dans son interface, puis conserve
les jetons de connexion dans le stockage de configuration de Home Assistant,
sans conserver le mot de passe.

## Entités

| Entité | Information |
| --- | --- |
| Connexion | Robot connecté au cloud, ou éteint/déconnecté |
| État de cuisson | Au repos, prêt, préchauffage, cuisson, pause, maintien au chaud, terminé… |
| Mode de cuisson | Manuel, programme, recette ou cuisson par ingrédient |
| Programme | Programme rapporté par le robot |
| Temps restant / temps écoulé | Secondes, selon la dernière mise à jour du robot |
| Durée programmée | Durée de consigne en secondes |
| Température de consigne | Température programmée en °C, pas une mesure de la cuve |
| Progression de la phase | Pourcentage pendant le préchauffage ou la dépressurisation |
| Recette | Titre de la recette en cours, si communiqué |
| Étape de recette | Numéro de l’étape, à partir de 1 |
| Erreur | Code d’erreur éventuel |
| Début du programme | Horaire de début transmis par le robot |
| Fin estimée de la phase | Estimation à partir du dernier temps restant, en cuisson ou maintien au chaud |
| Message du robot | Code de notification et sévérité en attribut |
| Cuisson en cours | Préchauffage, cuisson ou dépressurisation ; faux en pause et maintien au chaud |
| Événement de cuisson | Démarrage, pause, reprise, fin de phase, étape, notification ou erreur |

Le firmware apparaît également sur la page de l’appareil, lorsqu’il est transmis.
Le téléchargement des diagnostics fournit un résumé sans identifiants ni jetons.

Les mises à jour sont poussées par le cloud via MQTT ; aucun courtier MQTT local
n’est nécessaire. Le temps restant est la valeur reçue du robot, sans décompte
artificiel entre deux messages. Les champs non communiqués restent inconnus.
La carte optionnelle, elle, affiche un décompte **estimé** à partir de la fin de
phase calculée. Ce décompte s’arrête en pause. L’horaire de fin disparaît pendant
le préchauffage, une pause ou lorsque la durée n’est pas connue.
Quand le robot est éteint ou déconnecté, les entités restent disponibles : l’état
affiche **Éteint ou déconnecté** (`offline`), la connexion est désactivée, et les
valeurs de cuisson sont effacées et deviennent inconnues. Aucun ancien programme,
température ou horaire n’est conservé et aucune valeur n’est forcée à zéro.
« Cuisson en cours » devient inconnu : une coupure Wi-Fi ne prouve pas l’arrêt
de la cuisson. Avant le premier rapport, l’état reste inconnu. L’API ne permet pas
de distinguer une extinction d’une coupure de connexion du robot.
Quand le cloud est inaccessible, toutes les entités deviennent indisponibles et
la bibliothèque tente de se reconnecter automatiquement.

Les nouveaux appareils associés au même compte sont ajoutés lors de leur découverte
par la bibliothèque. Les appareils retirés du compte deviennent indisponibles ;
leurs anciennes entités peuvent être supprimées manuellement dans Home Assistant.

Cette intégration est **en lecture seule** : la bibliothèque n’expose pas de
commande pour démarrer, arrêter ou régler le robot. Elle nécessite Internet et
utilise l’API non officielle du cloud Groupe SEB. Le test réel confirme les champs
observés sur le Touch Pro ; les autres modes de cuisson et champs optionnels
restent à vérifier pendant leur utilisation sur ce modèle.

## Carte standard Home Assistant dans Cuisine

Utiliser la carte native **Entités**, dans la partie **Cuisine du tableau de bord
existant**. Elle affiche la connexion, l’état, le programme, le temps restant, la
température de consigne, la recette, l’étape et la fin de phase estimée du robot.
L’exemple [native-card.yaml](../examples/native-card.yaml) contient la structure :
remplacer ses identifiants d’exemple par les vrais identifiants des entités HA.
Aucun JavaScript n’est nécessaire. Le [guide OpenClaw](openclaw-install.fr.md)
utilise cette méthode, sans créer de tableau de bord ni de vue séparés. Si une
carte Companion existe déjà dans Cuisine, la mettre à jour sans créer de doublon.

## Carte Companion personnalisée (optionnelle)

Le Marketplace n’installe pas ce fichier automatiquement. Télécharger
`moulinex-companion-card.js` depuis la release et le copier dans `/config/www`.

La carte est fournie dans `www/moulinex-companion-card.js`. L’extraction de l’archive
dans `/config` la place à `/config/www/moulinex-companion-card.js`.

1. Activer le **mode avancé** dans votre profil Home Assistant si nécessaire.
2. Dans **Paramètres → Tableaux de bord → menu ⋮ → Ressources**, ajouter :
   URL `/local/moulinex-companion-card.js?v=0.2.2`, type **Module JavaScript**.
   Avec un tableau de bord entièrement en YAML, déclarer plutôt cette URL dans
   `lovelace.resources` avec `type: module`.
3. Rafraîchir le navigateur, modifier votre tableau de bord, ajouter une carte et
   chercher **Moulinex Companion**. Son éditeur permet de choisir le robot et le nom.

Configuration minimale, également fournie dans `examples/card.yaml` :

```yaml
type: custom:moulinex-companion-card
name: Mon Companion
```

La carte choisit automatiquement le premier appareil de l’intégration. Avec
plusieurs robots, choisir l’appareil dans son éditeur visuel. Elle retrouve ses
entités via le registre Home Assistant, même si leurs noms ont été personnalisés.
Après un changement d’identifiant d’entité, rafraîchir la page du tableau de bord.

Affichage : recette, programme traduit, étape, température de consigne, temps
restant, fin de phase estimée et messages du robot. L’anneau représente la
progression de la phase quand les données permettent de la calculer ; aucune
progression n’est inventée si elles manquent. Les valeurs sont masquées lorsque
le robot est déconnecté. La carte suit la langue française/anglaise et le thème
clair/sombre de Home Assistant, sans ressource externe.

`examples/card-preview.html` est un aperçu autonome avec des **données simulées**,
ouvrable dans un navigateur depuis le dossier du projet ou de l’archive.

## Notifications et automatisations

Le blueprint `blueprints/automation/moulinex/phase_finished.yaml` est inclus dans
l’archive. Après installation dans le dossier de configuration, aller dans
**Paramètres → Automatisations et scènes → Blueprints**, recharger les blueprints
si nécessaire, puis créer une automatisation avec **Moulinex — phase de cuisson
terminée**. Choisir l’entité événement du robot et les actions souhaitées.
L’action par défaut crée une notification dans Home Assistant ; on peut la remplacer
par une notification mobile ou une annonce sur une enceinte.

Une fin de phase correspond au passage à `done` ou `keep_warm` après une phase
active. Cela peut être une étape de recette, pas la recette entière. Le passage
suivant de `keep_warm` à `done` ne déclenche pas une seconde notification.

Événements disponibles : `started`, `paused`, `resumed`, `finished`,
`step_changed`, `notification`, `error`. L’entité événement expose le dernier
événement ; le bus `moulinex_cooking_event` permet de réagir uniquement aux nouveaux
événements, sans rejouer un ancien état au retour d’une connexion.
Le premier rapport au démarrage ou après reconnexion sert de référence.

Exemple d’automatisation manuelle (adapter l’identifiant d’entité) :

```yaml
alias: Companion — phase terminée
triggers:
  - trigger: event
    event_type: moulinex_cooking_event
    event_data:
      entity_id: event.mon_companion_evenement_de_cuisson
      type: finished
actions:
  - action: persistent_notification.create
    data:
      title: À table !
      message: "{{ trigger.event.data.recipe or 'Votre programme' }} : phase terminée."
```

Les codes de notification sont affichés tels que reçus : leur texte n’est pas
inventé. Les événements incluent le titre de recette et le numéro d’étape s’ils
sont disponibles. Aucun message n’est envoyé automatiquement sans qu’une
automatisation ait été configurée.

## Développement et test local

```bash
uv sync --frozen
uv run python scripts/probe.py
uv run pytest -q
uv run ruff check custom_components scripts tests
node --test tests/card.test.cjs
uv run python scripts/package.py
```

Créer un `.env` à partir de `.env.example` pour le test de connexion. Le script
n’affiche ni identifiants, ni jetons, ni identifiants uniques des appareils.
Il se déconnecte à la fin et ne conserve aucun jeton sur disque.

Les tests automatiques utilisent un client cloud simulé et les véritables modèles
de la bibliothèque. Ils vérifient les valeurs, les pertes de connexion, la gestion
des jetons, le flux de configuration, la découverte dynamique, la fermeture des
connexions et le chargement des plateformes dans Home Assistant.
Les tests de la carte vérifient la détection des entités, les pauses, les coupures,
les champs absents, le rendu des titres de recette, les langues et l’arrêt du
minuteur quand la carte est retirée.

## Dépannage, mises à jour et contributions

Consulter le [README principal](../README.md#troubleshooting), les
[notes de version](../CHANGELOG.md) et le [guide de contribution](../CONTRIBUTING.md).
Signaler les problèmes dans les [issues](https://github.com/pierrec18/ha-moulinex/issues),
sans identifiants, jetons ou captures brutes. Licence [MIT](../LICENSE).
