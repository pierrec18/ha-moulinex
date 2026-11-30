# Références et choix de conception

Projets consultés le 30 novembre 2026 :

- [Thermomix pour Home Assistant](https://github.com/surfingbytes/thermomix-ha) :
  suivi de recette et d’étape, état de cuisson, événements pour les automatisations,
  horaires de fin et distinction des températures.
- [Cookeo pour Home Assistant](https://github.com/piitaya/ha-cookeo) : suivi des
  programmes, début de cuisson et fin estimée, firmware sur la page de l’appareil,
  présentation et traduction des capteurs.
- [aiomoulinex](https://github.com/piitaya/python-moulinex) : client cloud utilisé
  par cette intégration. Le Companion Touch Pro transmet bien les données observées
  lors du test réel initial.
- [Entités d’événement Home Assistant](https://developers.home-assistant.io/docs/core/entity/event/)
  et [cartes personnalisées](https://developers.home-assistant.io/docs/frontend/custom-ui/custom-card/).

Les fonctionnalités ont été adaptées avec une implémentation propre au Companion,
sans copier de code de ces intégrations. Leurs fonctions spécifiques à Cookidoo,
au Bluetooth ou à d’autres robots ne sont pas transposées au Companion.

## Choix retenus

- Une seule connexion cloud par compte, découverte de ses robots et événements
  distincts pour chacun. Le mot de passe n’est pas stocké.
- Événements `started`, `paused`, `resumed`, `finished`, `step_changed`,
  `notification` et `error`, disponibles à la fois sur une entité événement et sur
  le bus `moulinex_cooking_event`. Le blueprint utilise le bus pour ne pas rejouer
  le dernier événement lors du retour d’une entité indisponible.
- Le premier état reçu établit une référence. Après une coupure cloud ou une
  extinction, le premier état suivant ne produit aucune notification de transition.
  Une notification déjà présente au chargement n’est donc pas annoncée comme nouvelle.
- `finished` désigne la fin d’une **phase de cuisson**, éventuellement une étape
  de recette. Le passage au maintien au chaud compte comme une fin ; le passage
  suivant de maintien au chaud à terminé ne la signale pas une seconde fois.
- La fin estimée concerne la phase en cours, y compris le maintien au chaud. Elle
  utilise l’heure de réception et le temps restant, et disparaît pendant une pause,
  un préchauffage, ou si le robot ne fournit pas de durée positive. Elle ne prétend
  pas prédire la fin de la recette entière.
- Les programmes connus sont traduits. Les identifiants de programmes et états
  inconnus restent disponibles en attributs pour le dépannage.
- Diagnostics limités à des champs autorisés : modèle, firmware, connexion, état
  normalisé. Aucun jeton, nom personnel, identifiant d’appareil ou titre de recette.
- Carte indépendante des noms d’entités : découverte par le registre Home Assistant,
  choix du robot dans un éditeur visuel, français/anglais et thèmes clair/sombre.
  Aucun bouton de commande, puisque la bibliothèque est en lecture seule.

## Limites de validation

La connexion réelle et les données de maintien au chaud ont été validées lors du
premier test. Les transitions de cuisson et les champs optionnels ont été testés
avec des états simulés et les vrais modèles de la bibliothèque, sans modifier la
cuisson du robot. Les tests chargent également les véritables plateformes dans
Home Assistant 2026.11.3. Les scénarios réels de recette restent à observer sur
le robot ; aucun total d’étapes ni température mesurée n’est inventé.

La carte possède un aperçu autonome avec des données simulées et des tests de
rendu HTML et de comportement. La vérification visuelle dans un navigateur
n’a pas pu être effectuée dans cette session : l’hôte de navigation était indisponible.
