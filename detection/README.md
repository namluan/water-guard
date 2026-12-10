# Détection : règle de seuil fuite (POC)

## La règle

> Si le **débit** d'un capteur dépasse son **seuil** pendant **3 pas consécutifs** (15 min simulées), on lève une alerte « fuite suspectée » sur ce capteur.

- **Pourquoi le débit :** une fuite est de l'eau en plus qui sort du réseau. Le réservoir et les tuyaux en amont doivent la fournir, donc leur débit monte.
- **Pourquoi 3 pas :** un pic isolé (bruit, mesure aberrante) ne doit pas déclencher d'alerte.
- **Une alerte par dépassement :** tant que le débit reste au-dessus du seuil, pas de nouvelle alerte. Il faut repasser dessous pour en lever une autre.
- **Mesure `BAD` (`value` à `null`) :** remet le compteur à zéro. On ne conclut pas à une fuite sans mesure.

## Les seuils ([seuils.json](seuils.json))

Seuil = débit normal + 20 %. En régime normal, les débits de la simulation WG-20 sont constants.

| Capteur | Débit normal | Seuil |
|---|---|---|
| `FLOW-01` | 10 L/s | 12 L/s |
| `FLOW-02` | 5 L/s | 6 L/s |
| `FLOW-03` | 3 L/s | 3,6 L/s |
| `FLOW-04` | 5 L/s | 6 L/s |
| `FLOW-05` | 3 L/s | 3,6 L/s |

## Lancer

Depuis la racine du dépôt (Python seul, aucune dépendance) :

```bash
python detection/leak_threshold.py                                   # régime normal : aucune alerte
python detection/leak_threshold.py --results wg20_fuite_results.csv  # fuite à J1 (WG-35)
```

Sur le scénario de fuite, `FLOW-01` (14,06 L/s) et `FLOW-02` (9,06 L/s) dépassent leur seuil dès 08:00. L'alerte est levée à 08:10, au 3e pas.

Tests : `python -m pytest tests/test_detection_seuil.py`.

## Limites (à traiter après le POC)

- Le script lit les CSV de la simulation, pas encore la base ni le flux MQTT. `detect_leaks()` prend une simple suite de `(date, {sensor_id: valeur})` : on pourra la brancher sur PostgreSQL sans la modifier.
- Seuils fixes : ils ne marchent que parce que la demande de la simulation est constante. Sur un vrai réseau, le débit varie dans la journée (pic du matin, creux de la nuit) : il faudra un seuil qui dépend de l'heure.
- Une petite fuite (moins de 20 % du débit) passe sous le seuil.
- Pas de localisation : l'alerte dit quels capteurs dépassent, pas où est la fuite (ici, J1 est en aval de `FLOW-02`).
