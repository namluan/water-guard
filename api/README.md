# API FastAPI (WG-69)

Lit les mesures dans PostgreSQL et les sert au dashboard Next.js, en REST et en WebSocket. Le dashboard ne parle jamais au broker MQTT.

## Lancer en local

Prérequis : la chaîne démarrée (`docker compose up -d` à la racine, qui remplit la base via le simulateur et l'ingestion) et le `.env` rempli. L'API lit le `.env` de la racine.

```bash
cd api
python -m venv .venv
.venv\Scripts\activate            # Windows ; sous Linux/Mac : source .venv/bin/activate
pip install -r requirements.in

uvicorn app.main:app --reload --port 8000
```

Documentation interactive : http://localhost:8000/docs

## Dépendances

- `requirements.in` : les dépendances directes, à modifier à la main.
- `requirements.txt` : toutes les dépendances avec leur version et leur empreinte figées, utilisé par l'image Docker. Après une modification de `requirements.in`, le régénérer depuis `api/` :

```bash
docker run --rm -v "$PWD:/w" -w /w python:3.12-slim sh -c "pip install -q pip-tools && pip-compile --generate-hashes --strip-extras --no-header --output-file requirements.txt requirements.in"
```

## Routes

| Route | Rôle |
|---|---|
| `GET /health` | L'API et la base répondent |
| `GET /sensors` | Les 11 capteurs, avec leur dernière valeur |
| `GET /sensors/{sensor_id}/measurements?limit=100` | Dernières mesures reçues d'un capteur, dans l'ordre d'arrivée (pas par date simulée : deux lancements du simulateur ne se mélangent pas) |
| `WS /ws/measurements` | Chaque nouvelle mesure, en direct. Filtre optionnel : `?sensors=PRES-01,FLOW-01` |

Une mesure a les champs du README (« Conventions de valeurs ») plus son `id` en base.

## Table `measurements`

Définie dans [`db/init/001_measurements.sql`](../db/init/001_measurements.sql) : une colonne par champ du message, plus `received_at`. La base refuse une mesure `BAD` avec une valeur, une grandeur ou une unité hors convention, et un message en double (`session`, `sensor_id`, `sequence`).

C'est l'ingestion (WG-24) qui écrit dans cette table, à partir des messages MQTT du simulateur (WG-22).
