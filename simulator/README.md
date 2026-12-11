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
| `--speed` | `REPLAY_SPEED` | `300` | 300 = 1 s réelle par pas de 5 min ; 30 = 10 s (période de la spec WG-14) ; 1 = temps réel |
| `--start` | `SIM_START` | `2026-01-05T00:00:00Z` | Date de départ du temps simulé |
| `--steps` | — | tous | Nombre de pas à rejouer |
| `--sensors` | — | `sensors.json` | Nom d'un fichier de `simulation/config` |
| `--results` | — | `wg20_results.csv` | Nom d'un CSV de `simulation/results` |

`--sensors` et `--results` prennent un **nom de fichier**, pas un chemin : le script ne lit rien en dehors de `simulation/config` et `simulation/results`.

Une session dure 289 pas, soit 289 s à la vitesse par défaut. Avec `--loop`, une nouvelle session (nouvel UUID, `sequence` à 0) démarre à la fin. Le temps simulé continue : la session 2 commence 5 min après la dernière mesure de la session 1 (06/01 00:05), jamais à nouveau au 05/01 00:00, pour que l'historique trié par date ne mélange pas deux sessions.

**Écart avec la spec WG-14 (choix pour la démo).** La spec prévoit une publication toutes les 10 s avec ±10 % de décalage aléatoire. Par défaut, le simulateur publie un pas par seconde (`--speed 300`), tous les capteurs ensemble et sans décalage, pour que les courbes bougent pendant la démo. `--speed 30` donne la période de 10 s de la spec.

## Scénario avec fuite (WG-35)

`simulation/results/wg20_fuite_results.csv` : même réseau, avec une fuite brutale à la jonction **J1** (trou de 16 mm) à partir de **08:00 simulées**, jusqu'à la fin des 24 h. Généré par :

```bash
python simulation/scripts/export_results.py --leak-node J1 --leak-diameter 0.016 --leak-start 8 --output wg20_fuite_results.csv
```

Ce qu'on voit à 08:00 :

| Capteur | Avant | Après | Pourquoi |
|---|---|---|---|
| `FLOW-01` (sortie du réservoir) | 10,0 L/s | 14,1 L/s | le réservoir fournit aussi l'eau perdue (≈ 4 L/s) |
| `FLOW-02` (J0 → J1) | 5,0 L/s | 9,1 L/s | la fuite est au bout de ce tuyau |
| `FLOW-03`, `FLOW-04`, `FLOW-05` | inchangés | inchangés | en aval de la fuite ou sur l'autre branche |
| `PRES-02` (J1) | 37,42 mH2O | 36,87 mH2O | la plus forte baisse de pression : c'est là que fuit l'eau |
| `LEVEL-01` | 9,31 m à 24 h | 9,13 m à 24 h | le réservoir se vide plus vite |

Avant 08:00, les valeurs sont celles du régime normal (écart ≤ 0,0001, dû aux arrondis). EPyT-Flow ne calcule les fuites qu'en m³/h : le script convertit le réseau pour la simulation et remet les débits en L/s dans le CSV.

Pour le rejouer avec Docker : `SIM_RESULTS=wg20_fuite_results.csv` dans le `.env`, puis `docker compose down -v` et `docker compose up -d --build`. À la vitesse par défaut, la fuite apparaît 96 s après le démarrage du simulateur.

## Messages

`measurement_date` est la date **simulée** (UTC, avec `Z`), jamais l'heure réelle. `sequence` vaut le numéro du pas. Une case vide dans le CSV donne `value: null` et `quality: BAD`. En régime normal, tout est `GOOD`.

## Tests

```bash
pip install pytest
python -m pytest simulator/tests
```

Ils vérifient les unités, les noms, la qualité, les dates, la séquence, et l'absence des écritures interdites (`bar`, `pression`, `good`, `J0`…).

## Dépendances

- `requirements.in` : dépendance directe (`paho-mqtt`).
- `requirements.txt` : versions et empreintes figées, utilisé par l'image Docker (`pip install --only-binary :all: --require-hashes`). Après une modification de `requirements.in`, le régénérer depuis `simulator/` :

```bash
docker run --rm -v "$PWD:/w" -w /w python:3.12-slim sh -c "pip install -q pip-tools && pip-compile --generate-hashes --strip-extras --no-header --output-file requirements.txt requirements.in"
```

## Docker (pour WG-25)

L'image se construit depuis la racine du dépôt. Service du `docker-compose.yml` :

```yaml
  simulator:
    build:
      context: .
      dockerfile: simulator/Dockerfile
    container_name: water-guard-simulator
    restart: unless-stopped
    environment:
      MQTT_HOST: mosquitto
      MQTT_PORT: "1883"
    depends_on:
      mosquitto:
        condition: service_started
      ingestion:
        condition: service_started
```

## Hors POC

Un seul client MQTT publie pour tous les capteurs (la spec WG-14 prévoit un client par capteur). Pas de heartbeat `status` ni de Last Will.
