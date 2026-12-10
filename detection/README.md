# Détection : règle de seuil fuite (WG-28)

Première des trois méthodes comparées (règle de seuil, règles expertes, Random Forest : cahier des charges EF-09, [protocole-tests.md](../protocole-tests.md)).

## La règle

> Si le **débit** d'un capteur dépasse son **seuil** pendant **2 pas consécutifs** (10 min simulées), on lève une alerte « fuite suspectée » sur ce capteur.

| Choix | Source |
|---|---|
| **Le débit qui monte** : une fuite est de l'eau en plus qui sort du réseau, le réservoir et les tuyaux en amont la fournissent. | Cahier des charges § 5 (glossaire) : une fuite donne « baisse de pression et hausse de débit, plusieurs capteurs voisins en même temps ». |
| **2 pas consécutifs** : l'alerte part 1 pas après le début de la fuite. | Cahier des charges § 4, « Détecter vite » : moins de 2 pas de mesure pour une fuite. [protocole-tests.md](../protocole-tests.md) § 4 : délai **médian** de moins de 2 pas. Avec 1 seul pas, un pic isolé déclencherait une alerte. |
| **Une mesure `BAD` remet le compteur à zéro** : on ne conclut pas à une fuite sans mesure. | Cahier des charges § 5 : « une pression inconnue n'est pas une pression nulle ». |
| **Une alerte par dépassement** : il faut repasser sous le seuil pour en lever une autre. | Choix d'implémentation, pour ne pas compter plusieurs fois la même fuite. |

Le délai se mesure comme dans [protocole-tests.md](../protocole-tests.md) § 3.4 : `(t_alerte − t_début) / pas`.

**Écart avec l'état de l'art** (Notion, page 02, volet 3) : il décrit la règle de seuil sur la pression (« si la pression descend sous X, alerte »). On la fait sur le débit, car sur la simulation WG-20 la pression de `PRES-02` baisse de 0,69 mH2O sur une journée normale (le réservoir se vide), plus que l'effet de la fuite à J1 (0,55 mH2O). Un seuil fixe sur la pression raterait la fuite ou se déclencherait seul.

## Les seuils ([seuils.json](seuils.json))

Seuil = débit normal + 20 %. En régime normal, les débits de la simulation WG-20 sont constants.

| Capteur | Débit normal | Seuil |
|---|---|---|
| `FLOW-01` | 10 L/s | 12 L/s |
| `FLOW-02` | 5 L/s | 6 L/s |
| `FLOW-03` | 3 L/s | 3,6 L/s |
| `FLOW-04` | 5 L/s | 6 L/s |
| `FLOW-05` | 3 L/s | 3,6 L/s |

**Les + 20 % ne viennent d'aucun document de cadrage.** C'est une valeur de départ : [protocole-tests.md](../protocole-tests.md) § 4 prévoit de régler les seuils sur le jeu de développement, puis de les figer le 25 janvier (#77).

## Lancer

Depuis la racine du dépôt (Python seul, aucune dépendance) :

```bash
python detection/leak_threshold.py                                   # régime normal : aucune alerte
python detection/leak_threshold.py --results wg20_fuite_results.csv  # fuite à J1 (WG-35)
```

Sur le scénario de fuite, `FLOW-01` (14,06 L/s) et `FLOW-02` (9,06 L/s) dépassent leur seuil dès 08:00. L'alerte est levée à 08:05, au 2e pas : **délai de 1 pas**.

Tests : `python -m pytest tests/test_detection_seuil.py`.

## Limites (à traiter après le POC)

- Le script lit les CSV de la simulation, pas encore la base ni le flux MQTT. `detect_leaks()` prend une simple suite de `(date, {sensor_id: valeur})` : on pourra la brancher sur PostgreSQL sans la modifier.
- Seuils fixes : ils ne marchent que parce que la demande de la simulation est constante. Le cahier des charges (§ 5, classe « normal ») prévoit des variations jour/nuit : il faudra un seuil qui dépend de l'heure.
- Une petite fuite (moins de 20 % du débit) passe sous le seuil.
- Pas de localisation : l'alerte dit quels capteurs dépassent, pas où est la fuite (hors périmètre, cahier des charges § 6).
