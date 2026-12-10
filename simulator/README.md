# Capteurs virtuels (WG-22)

Rejoue les mesures de la simulation WG-20 sur MQTT : un message par capteur et par pas de 5 min simulées, au format du README (« Conventions de valeurs »), sur `v1/<env>/telemetry/<sensor_id>`.

## Comment ça marche

1. `simulation/scripts/export_results.py` lance la simulation **une seule fois** et écrit `simulation/results/wg20_results.csv` (289 pas, une colonne par `sensor_id`). Le fichier est versionné : le simulateur n'a pas besoin d'EPyT-Flow.
2. `simulator/virtual_sensors.py` lit `sensors.json` et ce CSV, construit les messages et les publie.

À refaire seulement si le réseau ou `sensors.json` change : `python simulation/scripts/export_results.py` (nécessite `simulation/requirements.txt`).

## Lancer

Depuis la racine du dépôt, après `pip install -r simulator/requirements.txt` :

```bash
python simulator/virtual_sensors.py --dry-run --steps 2   # affiche les messages, sans broker
python simulator/virtual_sensors.py                       # publie sur localhost:1883, 1 s par pas
python simulator/virtual_sensors.py --loop                # recommence avec une nouvelle session
```

| Option | Variable | Défaut | Rôle |
|---|---|---|---|
| `--host`, `--port` | `MQTT_HOST`, `MQTT_PORT` | `localhost`, `1883` | Broker |
| `--env` | `MQTT_ENV` | `dev` | `dev` ou `prod` dans le topic |
| `--speed` | `REPLAY_SPEED` | `300` | 300 = 1 s réelle par pas de 5 min ; 1 = temps réel |
| `--start` | `SIM_START` | `2026-01-05T00:00:00Z` | Date de départ du temps simulé |
| `--steps` | — | tous | Nombre de pas à rejouer |

Une session dure 289 pas, soit 289 s à la vitesse par défaut. Avec `--loop`, une nouvelle session (nouvel UUID, `sequence` à 0) démarre à la fin.

## Messages

`measurement_date` est la date **simulée** (UTC, avec `Z`), jamais l'heure réelle. `sequence` vaut le numéro du pas. Une case vide dans le CSV donne `value: null` et `quality: BAD`. En régime normal, tout est `GOOD`.

## Tests

```bash
pip install pytest
python -m pytest simulator/tests
```

Ils vérifient les unités, les noms, la qualité, les dates, la séquence, et l'absence des écritures interdites (`bar`, `pression`, `good`, `J0`…).

## Docker (pour WG-25)

L'image se construit depuis la racine du dépôt. Service à ajouter à `docker-compose.yml` :

```yaml
  simulator:
    build:
      context: .
      dockerfile: simulator/Dockerfile
    container_name: water-guard-simulator
    restart: unless-stopped
    depends_on:
      - mosquitto
```

Le service `fake-measurements` (WG-69) devra être retiré une fois l'ingestion (WG-24) branchée, sinon la base reçoit deux sources.

## Hors POC

Un seul client MQTT publie pour tous les capteurs (la spec WG-14 prévoit un client par capteur). Pas de heartbeat `status` ni de Last Will.
