# Protocole de tests v1 : Water Guard

Ticket WG-32 | Responsable : Théo Grassien (ML, détection et évaluation) | Relecteur : Roland-Landry (DATA)

## Historique des versions

| Version | Date | Auteur | Changement |
| --- | --- | --- | --- |
| v0.1 | 08/12/2026 | Théo Grassien | Première version, à relire par DATA |

## 1. Objet

Ce document fixe, avant tout test, comment on mesure la qualité de la détection : les métriques, le découpage entre scénarios de développement et scénarios d'évaluation, et les critères de succès. Il est écrit avant d'avoir vu un seul résultat, pour qu'on ne puisse pas adapter la règle du jeu aux scores obtenus.

Il s'applique aux trois méthodes comparées (EF-09) : la règle de seuil (#28), les règles expertes (#42) et le Random Forest (#48).

Les exigences gardent les identifiants du cahier des charges v1 (US-xx, EF-xx, ENF-xx) et ne sont pas redéfinies ici. Les classes sont celles du glossaire des anomalies (cahier des charges § 5) : fuite, rupture de communication, mesure incohérente, plus la classe « normal ».

Hors de ce protocole :
- les situations ambiguës et les fautes simultanées : elles sont analysées dans une campagne séparée (#78) et n'entrent pas dans le F1 ;
- les tests de la chaîne (simulation, MQTT, base, interface) et les tests de sécurité : voir § 6.

## 2. Unité d'évaluation

- **Un scénario = un essai indépendant** (EF-07). Un long scénario découpé en fenêtres compte pour un seul essai : on ne compte jamais les fenêtres comme des essais.
- Dans la campagne principale, un scénario contient **soit aucune anomalie** (scénario normal), **soit une seule anomalie** d'une seule catégorie.
- La vérité terrain vient de l'oracle, écrit par le générateur de scénarios au format défini dans #15 (type d'anomalie, capteurs concernés, début, durée, label). On en tire pour chaque scénario : sa classe vraie, l'instant de début `t_début` et l'instant de fin `t_fin = t_début + durée`.
- Le temps est compté en **pas de mesure** (la fréquence est fixée dans #14). Les horodatages utilisés sont des dates de mesure, jamais l'heure de l'ordinateur : le résultat est donc le même quand on rejoue le scénario.

### 2.1 Ce que produit le détecteur

Pour chaque scénario et chaque méthode, le détecteur écrit un fichier de prédictions, sans jamais lire l'oracle (EF-14). Chaque alerte contient au minimum :

| Champ | Exemple | À quoi il sert |
| --- | --- | --- |
| Identifiant du scénario | `eval-0042` | Relier la prédiction à l'oracle |
| Méthode | `regles` | Seuil, règles ou Random Forest |
| Horodatage de l'alerte | date de mesure du dernier message utilisé | Calcul du délai |
| Catégorie | `fuite` / `rupture` / `incoherente` / `observation_insuffisante` | Classement |
| Capteurs concernés | `P03, Q01` | Analyse des erreurs (non noté en v1) |
| Version du code | tag Git | Traçabilité (EF-13) |

### 2.2 Comment on transforme les alertes en une prédiction par scénario

Ces conventions sont fixées maintenant, comme le demande le cahier des charges (§ 11).

| Situation | Prédiction retenue pour le scénario |
| --- | --- |
| Scénario avec anomalie, au moins une alerte dans la fenêtre `[t_début ; t_fin + 2 pas]` | Catégorie de la **première** alerte de la fenêtre (c'est celle sur laquelle l'exploitant agit) |
| Scénario avec anomalie, aucune alerte dans la fenêtre | « aucune alerte » : événement manqué |
| Première alerte de la fenêtre = « observation insuffisante » | Abstention : événement manqué |
| Scénario normal, au moins une alerte sur toute la durée | Catégorie de la première alerte : fausse alerte |
| Scénario normal, aucune alerte | « normal » |

Les alertes suivantes, et les alertes levées avant `t_début` dans un scénario avec anomalie, ne changent pas la prédiction : elles sont comptées dans le taux de fausses alertes secondaire (§ 3.3) et gardées pour l'analyse des erreurs (EF-08).

## 3. Métriques

### 3.1 Matrice de confusion

Une matrice par méthode, sur le jeu d'évaluation, avec la ligne « normal » (EF-05) :

| Vrai \ Prédit | Fuite | Rupture | Incohérente | Aucune alerte | Observation insuffisante |
| --- | --- | --- | --- | --- | --- |
| Fuite (40) | | | | | |
| Rupture de communication (40) | | | | | |
| Mesure incohérente (40) | | | | | |
| Normal (30) | | | | | |

### 3.2 F1 par classe et F1 macro (métrique principale)

Pour chaque classe c parmi fuite, rupture de communication, mesure incohérente :

- **VP_c** : scénarios de classe c prédits c ;
- **FP_c** : scénarios d'une autre classe, ou normaux, prédits c ;
- **FN_c** : scénarios de classe c prédits autrement (autre classe, aucune alerte ou observation insuffisante).

```
Précision_c = VP_c / (VP_c + FP_c)
Rappel_c    = VP_c / (VP_c + FN_c)
F1_c        = 2 × VP_c / (2 × VP_c + FP_c + FN_c)
F1 macro    = (F1_fuite + F1_rupture + F1_incoherente) / 3
```

Conventions :
- chaque anomalie a le même poids dans le F1 macro ; la classe « normal » n'entre pas dans la moyenne, mais ses fausses alertes pèsent sur la précision des trois classes ;
- une abstention (« observation insuffisante ») compte comme un événement manqué : elle ne disparaît pas des résultats ;
- division par zéro : si une classe n'est jamais prédite, sa précision vaut 0 ; si le dénominateur du F1 vaut 0, F1_c vaut 0 (équivalent de `zero_division=0` dans scikit-learn).

### 3.3 Fausses alertes

- **Taux principal** : part des 30 scénarios normaux qui ont au moins une alerte.
- **Taux secondaire** : nombre d'alertes levées hors d'une fenêtre d'anomalie, ramené à 24 h simulées, sur tous les scénarios. Il compte aussi les alertes en trop dans les scénarios avec anomalie.

### 3.4 Détection et délai

- **Taux de détection** par classe : part des scénarios avec anomalie qui ont au moins une alerte (toutes catégories confondues) dans la fenêtre. C'est la mesure de EF-04, séparée du classement.
- **Délai de détection** : `(t_alerte − t_début) / pas`, en pas de mesure, sur les scénarios détectés. On publie la médiane et le 90e centile, par classe.

### 3.5 Incertitude du score

Intervalle de confiance à 95 % du F1 macro (EF-05), par bootstrap stratifié : on tire 2 000 fois, avec remise, les scénarios à l'intérieur de chaque classe vraie (40, 40, 40, 30), on recalcule le F1 macro et on garde les centiles 2,5 et 97,5. La graine du bootstrap est fixée et versionnée.

### 3.6 Indicateurs complémentaires

| Indicateur | Comment on le mesure | Exigence |
| --- | --- | --- |
| Taux d'abstention | Part des scénarios avec anomalie dont la prédiction est « observation insuffisante » | EF-05 |
| Explicabilité | Part des alertes dont la fiche contient l'événement, la catégorie, les indices et les capteurs | EF-06, US-02 |
| Coût | Temps d'entraînement et de prédiction, sur la même machine | Critère de choix de l'état de l'art (§ 3.4) |

## 4. Découpage des scénarios

### 4.1 Deux jeux distincts

| Jeu | Contenu | Sert à | Qui voit l'oracle |
| --- | --- | --- | --- |
| Développement | 120 anomalies (40 par catégorie) et 30 scénarios normaux, plus si le Random Forest en a besoin | Régler les seuils et les règles, entraîner et valider le Random Forest, évaluation intermédiaire (#55) | Toute l'équipe |
| Évaluation | 120 anomalies (40 par catégorie) et 30 scénarios normaux, fixes | Campagne figée uniquement (#56) | L'évaluateur seul (Nam Luân, remplaçant Ghislain), après les prédictions |

Le jeu de développement peut être agrandi à tout moment (générer des scénarios ne coûte presque rien). Le jeu d'évaluation, lui, ne change plus une fois généré.

### 4.2 Comment on évite que l'évaluation soit faussée

1. **Graines séparées** : les deux jeux sont générés avec des plages de graines qui ne se recoupent pas (proposition : 1000 à 1999 pour le développement, 9000 à 9999 pour l'évaluation), notées dans le dépôt. Les mêmes lois de tirage sont utilisées dans les deux jeux (lieu, durée, intensité, consommation) : les deux jeux se ressemblent sans contenir les mêmes scénarios.
2. **Même répartition des variantes dans les deux jeux** (proposition, à valider avec DATA) :

   | Classe | Variantes injectées |
   | --- | --- |
   | Fuite (40) | 20 brutales, 20 progressives ; tailles et lieux variés |
   | Rupture de communication (40) | silence total, pertes intermittentes, plusieurs capteurs muets à la fois, répartis à parts égales (14, 13, 13) |
   | Mesure incohérente (40) | 10 valeurs figées, 10 sauts, 10 dérives lentes, 10 valeurs impossibles |
   | Normal (30) | au moins 10 situations normales difficiles : pic de consommation, bascule de pompe, retard réseau admissible |

3. **Découpage par scénario, jamais par fenêtre** : pour régler les règles ou entraîner le Random Forest sur le jeu de développement, la validation croisée se fait par groupes de scénarios (`StratifiedGroupKFold`, 5 plis) : les fenêtres d'un même scénario restent toujours du même côté.
4. **Oracle séparé du détecteur** : l'oracle du jeu d'évaluation est rangé dans un espace auquel le compte du détecteur n'a pas accès (#73, EF-14).
5. **Gel avant la campagne** : le 25 janvier, le code, les règles, les seuils et le modèle Random Forest sont figés par un tag Git (#77). Les prédictions sur le jeu d'évaluation sont produites avec cette version, puis l'évaluateur seul les compare à l'oracle.
6. **Pas de retouche après la campagne** : si un défaut est trouvé après avoir vu les scores, la correction donne une nouvelle version, et les deux résultats sont publiés, l'ancien et le nouveau, avec la raison du changement.

### 4.3 Déroulé de la campagne

1. Générer le jeu d'évaluation avec ses graines ; vérifier sa composition (§ 4.2) sans regarder les signaux.
2. Poser le tag de gel.
3. Lancer les trois méthodes sur le jeu d'évaluation : un fichier de prédictions par méthode (§ 2.1).
4. L'évaluateur lance le script de recalcul : prédictions + oracle → métriques des § 3.1 à 3.6.
5. Publier les résultats bruts, le script et les fichiers de prédictions dans le dépôt, pour que n'importe qui puisse refaire le calcul (ENF-02).

## 5. Critères de succès

### 5.1 Lien avec chaque exigence concernée

Chaque critère est chiffré, vérifiable par quelqu'un d'autre que l'auteur et comprend un cas négatif, comme le demande le cahier des charges (§ 8).

| Exigence | Critère de succès | Cas négatif (ce qui ne doit pas se produire) | Preuve | Tickets |
| --- | --- | --- | --- | --- |
| EF-05, US-01 | F1 macro ≥ 0,85 sur le jeu d'évaluation pour la méthode retenue (cible du sujet), publié avec son intervalle de confiance à 95 % | Un score calculé sur des scénarios déjà vus pendant le réglage | Matrice de confusion, F1 par classe, script de recalcul | #55, #56 |
| EF-04 | Taux de détection de 100 % visé pour chaque classe ; chaque scénario manqué est listé | Une anomalie sans alerte qui n'apparaît pas dans la liste des manqués | Tableau par classe (§ 3.4) | #42, #56 |
| ENF-03, EF-10 | Délai médian de moins de 2 pas de mesure pour une rupture de communication (cible proposée) | Un capteur actif déclenche une alerte « rupture » | Délais par scénario, scénarios normaux | #40, #56 |
| Objectif « détecter vite » (cahier § 4) | Délai médian de moins de 2 pas de mesure pour une fuite (cible proposée) | Alerte « fuite » avant `t_début` | Délais par scénario | #42, #56 |
| US-04, EF-05 | Taux de fausses alertes publié pour les 3 méthodes ; la méthode retenue a le plus bas, ou un écart justifié | Une fausse alerte non comptée parce qu'elle tombe dans un scénario avec anomalie | Taux principal et secondaire (§ 3.3) | #56 |
| US-05 | Dans les scénarios « plusieurs capteurs muets », aucune prédiction « fuite » | Silence de plusieurs voisins classé « fuite » | Ligne « rupture » de la matrice de confusion | #42, #56 |
| EF-05 | Abstentions comptées comme manquées et publiées | Une abstention retirée du calcul | Colonne « observation insuffisante » | #49, #56 |
| EF-07 | 120 anomalies (40 par catégorie) et 30 normaux dans le jeu d'évaluation, chacun rejouable avec sa graine ; jeux de développement et d'évaluation sans graine commune ; relecture croisée de 10 % des annotations | Un scénario présent dans les deux jeux, ou une fenêtre comptée comme un essai | Liste des graines par jeu, rapport de relecture | #38, #46, #47 |
| EF-08 | Au moins 5 fausses alertes expliquées, dont des situations normales difficiles ; événements manqués et cas ambigus publiés | Une erreur retirée de l'analyse | Études de cas | #57 |
| EF-09 | Tableau seuil / règles / Random Forest sur le même jeu : F1 par classe, F1 macro, fausses alertes, délai ; décision prise avec la règle du § 5.2 | Une méthode évaluée sur un autre jeu, ou réglée après la campagne | Tableau comparatif | #28, #42, #48, #56 |
| EF-06, US-02 | 100 % des alertes de la campagne ont une fiche complète (événement, catégorie, indices, capteurs) | Une alerte sans indice | Comptage sur les fichiers de prédictions | #49, #50 |
| EF-13, US-03, ENF-02 | Rejouer 3 scénarios tirés au hasard avec leur configuration et leur graine donne les mêmes prédictions et les mêmes scores | Deux exécutions avec la même graine qui donnent des résultats différents | Comparaison des fichiers de prédictions | #60, #76 |
| EF-14 | Le compte du détecteur ne peut pas lire l'oracle | Une tentative de lecture qui réussit | Test négatif automatisé | #73 |
| EF-02 | Dans chaque scénario du jeu d'évaluation, l'anomalie apparaît dans les données à l'instant noté par l'oracle | Une anomalie déclarée dans l'oracle mais absente des données | Contrôle automatique à la génération | #35, #36, #37, #38 |

### 5.2 Règle de décision entre les méthodes

Reprise de l'état de l'art technique (§ 3.6), à valider avec le mentor :
- si les règles expertes atteignent F1 macro ≥ 0,85 et que le Random Forest n'apporte pas de gain net, on garde les règles seules, plus simples à expliquer ;
- gain net (proposition) : au moins + 0,05 de F1 macro, ou un taux de fausses alertes au moins deux fois plus bas avec un F1 macro au plus 0,02 en dessous ;
- si le Random Forest fait nettement mieux, on adopte une solution mixte : règles pour les cas évidents (capteur muet, valeur impossible ou figée), Random Forest pour départager les cas proches (petite fuite progressive, capteur qui dérive).

### 5.3 Si la cible n'est pas atteinte

Un F1 macro inférieur à 0,85 n'est pas caché : il est publié avec son intervalle de confiance, la matrice de confusion et l'analyse des erreurs (EF-08), et le rapport explique quelles classes se confondent et pourquoi (risque « F1 < 0,85 » de la roadmap).

## 6. Exigences non couvertes par ce protocole

| Exigence | Où elle est testée |
| --- | --- |
| EF-01, EF-03, ENF-02 (installation) | Critères de recette du POC (analyse fonctionnelle, RP-01 à RP-06) |
| EF-11, EF-12 | Tests du contrôle des messages et du mode dégradé (#71, #72) |
| ENF-01, ENF-05, ENF-06 | Modèle de menaces STRIDE et tests négatifs (#52, #74, #75) |
| ENF-04 | README et formats décrits dans le dépôt (#14, #15, #60) |

## 7. Points ouverts

- **Format de l'oracle** : les noms de champs utilisés ici (type, capteurs concernés, début, durée, label) seront alignés sur le schéma de #15 dès qu'il est fusionné.
- **Pas de mesure** : les délais sont exprimés en pas tant que la fréquence n'est pas fixée (#14) ; ils seront aussi donnés en secondes.
- **Cible de délai pour une rupture** : la règle « aucun message depuis 2 pas » (état de l'art § 3.5) donne un délai d'au moins 2 pas, alors que ENF-03 demande moins de 2 pas. Il faut choisir entre baisser la règle à 1 pas ou fixer la cible à 2 pas au plus.
- **Délai pour une mesure incohérente** : pas de cible dans le cahier des charges ; il est mesuré en v1 et la cible sera fixée avec l'équipe.
- **Valeurs marquées « proposition »** (plages de graines, répartition des variantes, gain net) : à confirmer à la relecture.

## 8. Relecture

| Relecteur | Rôle | Date | Statut |
| --- | --- | --- | --- |
| Roland-Landry | DATA | | À faire |
