# Ingestion — MQTT subscriber to PostgreSQL (WG-24)

## Role

The ingestion service subscribes to `v1/+/telemetry/+` with QoS 1.

For every message, it:

- checks the topic structure;
- validates the JSON payload with Pydantic;
- checks that the payload sensor ID matches the topic sensor ID;
- stores valid measurements in PostgreSQL;
- stores the sensor measurement timestamp and the reception timestamp;
- ignores MQTT duplicates using `(session, sensor_id, sequence)`;
- records rejected messages in `rejected_messages`.

## Start the services

```bash
docker compose up -d
```

## Install the dependencies

```bash
pip install -r requirements.txt
```

## Start the subscriber

```bash
python -m ingestion.subscriber
```

## Publish test measurements

In another terminal:

```bash
python tools/pub.py docs/exemples/message-good.json --now
python tools/pub.py docs/exemples/message-good.json
python tools/pub.py docs/exemples/message-bad.json
python tools/pub.py docs/exemples/message-invalide.json
python tools/pub.py docs/exemples/message-usurpe.json
python tools/pub.py raw oops
```

Expected behavior:

- the first valid message is stored;
- the second publication of the same message is ignored as a duplicate;
- a BAD measurement with a null value is stored;
- an incompatible unit is refused;
- a sensor ID that differs from the topic is refused;
- a non-JSON payload is refused.

## Query the stored measurements

```bash
docker compose exec postgres psql -U waterguard -d waterguard -c "SELECT sensor_id, quantity, value, unit, quality, sequence, session, measurement_date, received_at FROM measurements ORDER BY measurement_date DESC LIMIT 10;"
```

## Query the transmission delay

```bash
docker compose exec postgres psql -U waterguard -d waterguard -c "SELECT sensor_id, sequence, measurement_date, received_at, received_at - measurement_date AS delay FROM measurements ORDER BY received_at DESC LIMIT 5;"
```

## Query the rejected messages

```bash
docker compose exec postgres psql -U waterguard -d waterguard -c "SELECT topic, reason, received_at FROM rejected_messages ORDER BY received_at DESC;"
```

## Run the tests

```bash
python -m pytest tests/test_ingestion.py -v
```

Malformed messages are rejected and logged. Duplicate MQTT messages are ignored and are not stored twice.