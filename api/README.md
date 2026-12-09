# API FastAPI (WG-69)

Lit les mesures dans PostgreSQL et les sert au dashboard Next.js, en REST et en WebSocket. Le dashboard ne parle jamais au broker MQTT.

## Lancer en local

Prérequis : PostgreSQL démarré (`docker compose up -d` à la racine) et le `.env` rempli. L'API lit le `.env` de la racine.

```bash
cd api
python -m venv .venv
.venv\Scripts\activate            # Windows ; sous Linux/Mac : source .venv/bin/activate
pip install -r requirements.txt

python -m scripts.fake_measurements --period 2   # terminal 1 : fausses mesures
uvicorn app.main:app --reload --port 8000        # terminal 2 : l'API
```

Documentation interactive : http://localhost:8000/docs

## Routes

| Route | Rôle |
|---|---|
| `GET /health` | L'API et la base répondent |
| `GET /sensors` | Les 11 capteurs, avec leur dernière valeur |
| `GET /sensors/{sensor_id}/measurements?limit=100` | Dernières mesures d'un capteur, de la plus ancienne à la plus récente |
| `WS /ws/measurements` | Chaque nouvelle mesure, en direct. Filtre optionnel : `?sensors=PRES-01,FLOW-01` |

Une mesure a les champs du README (« Conventions de valeurs ») plus son `id` en base.

## Table `measurements` (provisoire)

Définie dans [`db/init/001_measurements.sql`](../db/init/001_measurements.sql) : une colonne par champ du message, plus `received_at`. La base refuse une mesure `BAD` avec une valeur, une grandeur ou une unité hors convention, et un message en double (`session`, `sensor_id`, `sequence`).

À confirmer avec l'ingestion (WG-24) : c'est elle qui écrira dans cette table. Le script `scripts/fake_measurements.py` la remplit en attendant ; il sera supprimé quand l'ingestion fonctionnera.
