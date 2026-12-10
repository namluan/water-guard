## Analyse fonctionnelle : Water Guard

## Historique des versions :
Versions - 0.1 ; date - 07/12/2026 / Auteur : Nam Luân

Ce document décrit ce que le système doit permettre de faire (cas d'usage) et vérifie que chaque exigence du cahier des charges est reliée à un cas d'usage et à un test. 
Les exigences gardent les identifiants du cahier des charges (US-xx, EF-xx, ENF-xx) et elles ne sont pas redéfinies ici.

## Acteurs
 
| Acteur | Rôle | Source |
| --- | --- | --- |
| Exploitant d'astreinte | Reçoit les alertes et décide d'envoyer ou non une équipe | Cahier des charges § 3 (utilisateur) |
| Responsable du service de l'eau | Suit le nombre d'alertes et de fausses alertes | Cahier des charges § 3 (client), US-04 |
| Évaluateur | Rejoue les scénarios et vérifie les preuves | US-03, US-07 |
| Simulateur | Acteur système : produit les mesures des capteurs virtuels | EF-01 |
 
Cas d'usage 
flowchart LR
  EXP([Exploitant d'astreinte])
  RSP([Responsable du service])
  EVA([Évaluateur])
  SIM([Simulateur])
  CU01[CU-01 Suivre un capteur en direct]
  CU02[CU-02 Recevoir une alerte expliquée]
  CU03[CU-03 Ne pas conclure à une fuite si des voisins se taisent]
  CU04[CU-04 Constater la perte d'observabilité]
  CU05[CU-05 Rejouer un scénario]
  CU06[CU-06 Vérifier qu'un accès interdit est refusé]
  CU07[CU-07 Suivre alertes et fausses alertes]
  CU08[CU-08 Publier les mesures simulées]
  EXP --- CU01
  EXP --- CU02
  EXP --- CU03
  EXP --- CU04
  EVA --- CU05
  EVA --- CU06
  RSP --- CU07
  SIM --- CU08

  | ID | Cas d'usage | Acteur | Déroulement normal | Cas alternatifs ou d'erreur | Liens | Dans le POC |
| --- | --- | --- | --- | --- | --- | --- |
| CU-08 | Publier les mesures simulées | Simulateur | Le simulateur calcule l'état du réseau, les capteurs virtuels publient leurs mesures en MQTT au format défini, la chaîne les stocke | Message mal formé : refusé et journalisé (EF-11) | EF-01, EF-03 | Oui |
| CU-01 | Suivre un capteur en direct | Exploitant | L'exploitant ouvre le tableau de bord et voit la courbe d'un capteur se mettre à jour | Plus de mesures reçues : voir CU-04 | EF-03, EF-06 | Oui (courbes) |
| CU-02 | Recevoir une alerte expliquée | Exploitant | Une anomalie est détectée, une fiche d'alerte affiche l'événement, la catégorie estimée, les indices et les capteurs concernés | Preuves insuffisantes : réponse « observation insuffisante » | US-01, US-02, EF-04, EF-05, EF-06, EF-13 | Non |
| CU-03 | Ne pas conclure à une fuite si des voisins se taisent | Exploitant | Plusieurs capteurs voisins se taisent ensemble : le système classe « rupture de communication » | Capteur seul qui s'écarte de ses voisins : « mesure incohérente » | US-05, EF-10 | Non |
| CU-04 | Constater la perte d'observabilité | Exploitant | Le broker tombe : l'interface affiche « perte d'observabilité » en quelques secondes | Aucune ancienne valeur n'est affichée comme actuelle | US-06, EF-12 | Non |
| CU-05 | Rejouer un scénario | Évaluateur | L'évaluateur relance un scénario avec sa configuration et sa graine et retrouve le même résultat | Graine différente : résultat différent attendu | US-03, EF-07, EF-13, ENF-02 | Non |
| CU-06 | Vérifier qu'un accès interdit est refusé | Évaluateur | Un capteur non autorisé tente de publier : il est refusé et le refus est journalisé | Connexion sans certificat valide : refusée | US-07, ENF-01, ENF-05, ENF-06, EF-14 | Non |
| CU-07 | Suivre alertes et fausses alertes | Responsable du service | Le responsable consulte le nombre d'alertes et le taux de fausses alertes | — | US-04, EF-05, EF-08 | Non |


## Critères de recette du POC
 
Ces tests précisent ce que le POC doit montrer le 11/12. Ils reprennent les critères de test du cahier des charges et ceux des tickets du sprint. RP-05 est le cas négatif que le cahier des charges demande pour chaque test. Les valeurs marquées « cible proposée » sont à confirmer par l'équipe.
 
| ID | Ce qu'on vérifie | Comment on le teste | Exigence (cahier des charges) |
| --- | --- | --- | --- |
| RP-01 | Le simulateur produit des courbes de pression et de débit sans anomalie, avec un bruit paramétrable | 7 jours simulés, chaque capteur reste dans ses bornes min et max fixées | EF-01 |
| RP-02 | Un capteur virtuel publie des messages conformes au format défini | Un message reçu sur le broker contient les champs du format (identifiant, grandeur, valeur et unité, qualité, séquence, session, date de mesure) | EF-03 |
| RP-03 | Les mesures arrivent dans PostgreSQL | Sur 1 h de fonctionnement, au moins 99 % des messages publiés sont en base avec leur horodatage (cible proposée au cahier des charges) | EF-03 |
| RP-04 | Le tableau de bord affiche un capteur en direct | Une nouvelle mesure publiée apparaît sur la courbe en moins de 5 s (cible proposée) | EF-06 |
| RP-05 | Cas négatif : un message mal formé n'entre pas en base | Un message au schéma invalide est refusé et n'est pas inséré | EF-03 |
| RP-06 | Toute la chaîne démarre en une commande | Sur une machine propre, une seule commande lance broker, base, API, tableau de bord et simulateur | ENF-02 |
