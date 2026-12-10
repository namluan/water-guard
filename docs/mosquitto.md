# Mosquitto MQTT broker

## Purpose

This component installs Mosquitto in a Docker container and tests sensor
publication and subscription using the topics defined in WG-14.

## Start the broker

From the repository root:

```bash
docker compose up -d
```

Check the running containers:

```bash
docker compose ps
```

Display the broker logs:

```bash
docker compose logs mosquitto
```

Stop the broker:

```bash
docker compose down
```

## MQTT endpoint

| Property | Value |
|---|---|
| Broker | Mosquitto 2 |
| Host | `localhost` |
| Port | `1883` |
| Protocol | MQTT |

This configuration is intended for local testing only.

## Topics

Topics are defined in
[`specification-mqtt-capteurs.md`](./specification-mqtt-capteurs.md).

Examples:

```text
v1/dev/telemetry/P03   (sensor measurements)
v1/dev/status/P03      (heartbeat / availability)
```

## Publication and subscription test

With the broker running, use two terminals.

Terminal 1 — subscriber:

```bash
docker compose exec mosquitto mosquitto_sub -t "v1/+/telemetry/+" -v
```

Terminal 2 — publisher:

```bash
docker compose exec mosquitto mosquitto_pub -h localhost -t "v1/dev/telemetry/P03" -m '{"schema_version":"1.0","sensor_id":"P03","quantity":"pressure","value":3.2,"unit":"bar","quality":"good","sequence":1542,"session":"7f3c1a2e-9b4d-4e8a-8c1f-2d5b6a9e0c47","measurement_date":"2026-12-03T14:02:05Z"}'
```

Expected in terminal 1 — the message echoed with its topic:

```text
v1/dev/telemetry/P03 {"schema_version":"1.0","sensor_id":"P03","quantity":"pressure","value":3.2,"unit":"bar","quality":"good","sequence":1542,"session":"7f3c1a2e-9b4d-4e8a-8c1f-2d5b6a9e0c47","measurement_date":"2026-12-03T14:02:05Z"}
```