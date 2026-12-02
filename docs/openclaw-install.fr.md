# Installer Moulinex avec OpenClaw

Ce guide délègue les manipulations à un OpenClaw **déjà connecté** à un MCP Home
Assistant. Les outils disponibles dépendent du serveur MCP et de ses droits :
certains peuvent seulement lire/contrôler des entités, d’autres gérer des fichiers,
le Marketplace, des intégrations ou des tableaux de bord. La présence d’un MCP
ne garantit donc pas qu’il puisse installer une intégration Python.

Référence : [fonctionnalités MCP de Home Assistant](https://www.home-assistant.io/integrations/mcp_server/).
Le guide ne suppose aucun nom d’outil propre à un serveur tiers : OpenClaw doit
d’abord inspecter ceux qui lui sont réellement exposés.

## Message à transmettre à OpenClaw

```text
Installe et configure l’intégration publique Moulinex pour mon i-Companion Touch Pro :
https://github.com/pierrec18/ha-moulinex
Version à installer : v0.2.2.
Documentation : README.md et docs/README.fr.md dans ce dépôt.

Utilise ton MCP Home Assistant pour réaliser les manipulations disponibles.

1. Identifie la version et le type d’installation HA, le dossier de configuration
   et les outils MCP effectivement disponibles. La version cible/testée est
   Home Assistant 2026.11.3 (Python 3.14). Si ma version est plus ancienne, signale
   l’incompatibilité plutôt que d’installer en force ou de mettre HA à jour.
   Préserve mes intégrations, automatisations et tableaux de bord existants et
   crée une sauvegarde de la configuration avant de la modifier si tes outils
   le permettent.

2. Sur HA 2026.11+, utilise le Marketplace : ajoute le dépôt comme dépôt
   personnalisé de type Intégration, puis installe Moulinex v0.2.2. Ne cherche pas
   à installer l’ancienne intégration HACS sur ces versions. Si le Marketplace
   n’est pas accessible à tes outils mais que tu as un accès autorisé aux fichiers,
   télécharge le bundle de la release v0.2.2 et copie uniquement son dossier
   custom_components/moulinex dans le dossier custom_components de HA.
   Le résultat doit inclure /config/custom_components/moulinex/manifest.json
   (adapte /config au vrai dossier de configuration). Ne copie aucun .env.

3. Le Marketplace ne copie que l’intégration. Installe aussi, depuis cette release :
   - phase_finished.yaml vers
     /config/blueprints/automation/moulinex/phase_finished.yaml.
   Vérifie les fichiers téléchargés avec SHA256SUMS. Ne remplace aucun autre fichier.
   Si tes outils ne permettent pas de télécharger/écrire ces fichiers, indique
   précisément l’étape manuelle nécessaire et attends sa réalisation pour la suite.
   Pour le tableau de bord, utilise une carte native HA : aucun fichier JavaScript
   ni ressource de carte personnalisée n’est nécessaire.

4. Tu peux redémarrer Home Assistant une fois les fichiers installés. Attends que
   le MCP se reconnecte, puis vérifie l’absence d’erreur de chargement Moulinex.

5. Ouvre ou démarre le flux d’ajout de l’intégration Moulinex. Je saisirai mes
   identifiants dans le formulaire Home Assistant ; sélectionne Moulinex (FR).
   Ne me demande pas de coller mon mot de passe dans le chat et ne le stocke pas
   dans un fichier. Si le compte est déjà configuré, utilise l’entrée existante.

6. Inspecte mes tableaux de bord et trouve la partie « Cuisine » dans mon
   tableau de bord existant (vue ou section selon son organisation).
   Ajoute à cet emplacement une carte native Home Assistant de type « entities »,
   titre « i-Companion », show_header_toggle: false.
   Retrouve les vrais entity_id du robot dans le registre : connexion, état de
   cuisson, programme, temps restant, température de consigne, recette, étape,
   et fin de phase estimée si disponible. Ajoute ces entités avec des libellés
   français. L’exemple examples/native-card.yaml indique la structure ; ses
   identifiants sont des exemples à remplacer par les valeurs du registre.
   Si une carte i-Companion existe déjà dans Cuisine, mets-la à jour sans doublon.
   Préserve toutes les autres cartes et l’organisation actuelle. Respecte le
   mode de gestion du tableau de bord (stockage ou YAML) ; ne réécris pas
   directement les fichiers .storage. S’il y a plusieurs emplacements Cuisine
   et aucun choix évident, demande lequel modifier avant d’écrire.
   Ne crée ni tableau de bord séparé « Companion », ni nouvelle vue dédiée.
   N’installe pas la carte custom:moulinex-companion-card pour cette demande.

7. Depuis le blueprint « Moulinex — phase de cuisson terminée », crée une
   automatisation associée à la véritable entité événement du robot. Garde
   l’action de notification persistante dans Home Assistant ; ne configure
   aucune notification externe sans ma demande. La notification concerne la
   fin d’une phase, éventuellement une étape de recette, pas forcément le plat.

8. Vérifie les entités réellement créées (jusqu’à 17 par appareil dans cette
   version), leur disponibilité, la connexion du robot, les journaux et la carte
   si tes outils peuvent la rendre. Si le robot est éteint, signale que les
   l’état est « Éteint ou déconnecté », les valeurs de cuisson sont inconnues,
   et invite-moi à l’allumer. Réserve « indisponible » aux pertes d’accès au cloud
   ou aux appareils retirés du compte. N’invente
   aucune température/recette, ne lance aucune cuisson et ne simule pas de
   changement d’état sur les vraies entités pour prétendre avoir testé le robot.

Termine par les étapes réalisées, les identifiants réels des entités, le lien du
tableau de bord, les vérifications faites et les éventuelles étapes restantes.
N’annonce pas une installation réussie sans avoir vérifié le chargement effectif.
```

## Si le MCP ne suffit pas

Un MCP limité aux entités ne peut pas écrire le code Python sur l’hôte HA.
Installer alors le backend via le Marketplace dans l’interface Home Assistant,
ou copier les fichiers avec un accès existant au dossier de configuration
(File editor, partage Samba, SSH, volume Container). Il n’est pas nécessaire
de donner de nouveaux droits à un MCP simplement pour cette installation.
Après le redémarrage et la connexion du compte, OpenClaw peut reprendre avec
les outils dont il dispose pour lire les entités ou configurer le tableau de bord.

Le dossier `.env` du développeur n’est ni nécessaire ni présent dans les releases.
L’intégration authentifie chaque utilisateur avec son propre compte Moulinex.
