# WATER-GUARD - Scénarios annotés (WG-15):

Une annotation décrit la cause injectée pendant "un essai indépendant". Le générateur écrit une annotation par scénario. L’évaluateur la rapproche des prédictions grâce à `scenario_id`. Le détecteur ne reçoit ni l’annotation ni les labels du jeu d’évaluation (EF-14).

Le [schéma JSON v1.0](schemas/scenario-1.0.schema.json) applique les conventions du [protocole WG-32](../protocole-tests.md) et utilise les [capteurs WG-20](../simulation/config/sensors.json). La campagne principale accepte au plus une anomalie par essai. Les fautes simultanées relèvent de WG-78.

## Champs obligatoires:

| Champ | Type | Règle |

| `anomaly_type` | chaîne ou `null` | Variante précise injectée, par exemple `valeur_figee`. |
| `sensor_ids` | tableau de chaînes | Identifiants uniques du réseau. Pour une fuite, ce sont les capteurs témoins retenus. Pour un défaut, ce sont les capteurs ciblés. |
| `start_step` | entier ≥ 0 ou `null` | Premier pas affecté. Le pas 0 correspond au début de l’essai. |
| `duration_steps` | entier ≥ 0 | Durée de l’injection. Au moins un pas en cas d’anomalie. |
| `label` | chaîne | Classe vraie utilisée par ML pour évaluer la prédiction. |
| `scenario_id` | chaîne | Identifiant stable, unique dans la campagne. Utiliser un identifiant neutre comme `dev-0001`. |
| `seed` | entier ≥ 0 | Graine associée à la configuration du générateur pour le rejeu. |
| `schema_version` | chaîne | Version du contrat, actuellement `"1.0"`. |

## Correspondance entre injection et classe:

| `label` | `anomaly_type` autorisé | Capteurs | Effet attendu |

| `fuite` | `fuite_brutale`, `fuite_progressive` | Au moins deux témoins | L’état hydraulique change. Les capteurs fonctionnent. |
| `rupture` | `silence_total`, `pertes_intermittentes` | Un ou plusieurs | Des messages manquent. L’hydraulique reste inchangée. |
| `incoherente` | `valeur_figee`, `saut`, `derive_lente`, `valeur_impossible` | Un seul | Le capteur transmet une valeur erronée. L’hydraulique reste inchangée. |
| `normal` | `null` | Liste vide | Aucune injection. `start_step` vaut `null` et `duration_steps` vaut 0. |

Une rupture sur plusieurs capteurs reste un seul événement. Une absence de message ne vaut jamais une pression nulle. Pour un essai normal, l’évaluateur recherche les fausses alertes sur toute la durée de l’essai. La réponse `observation_insuffisante` est réservée au détecteur.

## Temps simulé:

Un pas vaut 300 secondes dans WG-20. L’origine est la date simulée de départ de l’essai, même si les premiers messages manquent. La vitesse de rejeu MQTT ne change pas les annotations.

L’injection occupe les pas à partir de `start_step` inclus jusqu’à `end_step = start_step + duration_steps` exclu. Pour les pertes intermittentes, cette durée couvre toute la période pendant laquelle les pertes sont activées.

Par exemple, une rupture au pas 120 pendant 3 pas touche les pas 120, 121 et 122. Le pas 123 marque la reprise. Pour noter la détection, WG-32 § 2.2 retient la première alerte entre les pas 120 et 125 inclus, avec la tolérance de deux pas après la fin. Cette tolérance ne modifie pas la durée annotée.

## Trois exemples de développement

Les heures ci-dessous supposent un départ à minuit UTC. Chaque ligne correspond à un essai distinct.

| Annotation | Cause | Période simulée | Capteurs |
| --- | --- | --- | --- |
| [dev-0001](exemples/scenario-fuite.json) | Fuite brutale | 08 h à minuit, 192 pas | FLOW-01, FLOW-02, PRES-02, PRES-03 |
| [dev-0002](exemples/scenario-rupture.json) | Silence simultané | 10 h à 10 h 15, 3 pas | PRES-04, PRES-05 |
| [dev-0003](exemples/scenario-incoherente.json) | Pression figée | 14 h 30 à 15 h, 6 pas | PRES-03 |

Le premier exemple reprend les horaires de la [démonstration WG-35](../simulator/README.md). Au pas 96, FLOW-02 passe d’environ 5,00 à 9,06 L/s et PRES-02 de 37,42 à 36,87 mH2O. La fuite dure jusqu’à la borne des 24 h, soit 288 − 96 = 192 intervalles. Les deux autres exemples illustrent des injections à réaliser dans WG-36 et WG-37.

Les identifiants et les graines sont illustratifs. Pour rejouer un essai, conserver aussi la configuration versionnée du réseau et de l’injection, l’origine du temps et la version du code. Le schéma contrôle une annotation à la fois. Le générateur vérifie la cohérence avec la durée et les mesures de l’essai, l’unicité des identifiants et la séparation des graines entre développement et évaluation (WG-38, WG-46).

## Vérification

Depuis la racine du dépôt, avec les dépendances de `requirements.txt` installées, lancer la commande suivante.

```bash
python -m pytest -q tests/test_wg15_scenarios.py
```

Les tests couvrent les trois fichiers, le régime normal, les autres variantes, la liste des capteurs et les annotations invalides. Par exemple, une pression figée associée au label `fuite` doit être refusée.



Relecture ML attendue : Il faut vérifier les correspondances entre variantes et labels, le nombre de capteurs témoins et les bornes temporelles avec WG-32. Consigner l’avis dans la PR ou le document de revue.