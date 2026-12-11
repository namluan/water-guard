"""WG-24 - Ingestion: MQTT subscriber -> PostgreSQL (WATER-GUARD).

Subscribes to v1/+/telemetry/+ (QoS 1), checks each message
(topic/payload identity, Pydantic validation per WG-14 schema),
then inserts it into the measurements table with received_at.
QoS 1 duplicates are removed by the UNIQUE constraint in the database.
Refusals are logged in rejected_messages.
Both tables are defined in db/init (created at startup if they do not exist).
"""
import json
import logging
import os
from pathlib import Path

import psycopg
import paho.mqtt.client as mqtt
from dotenv import load_dotenv
from pydantic import ValidationError

from schemas.message_capteur import SensorMessage


ROOT = Path(__file__).resolve().parents[1]
DB_INIT = ROOT / "db" / "init"

load_dotenv(ROOT / ".env")

MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-8s %(message)s",
)

log = logging.getLogger("ingestion")


def connection_params() -> dict:
    """PostgreSQL connection read from the POSTGRES_* variables of the .env."""
    return {
        "host": os.getenv("POSTGRES_HOST", "localhost"),
        "port": int(os.getenv("POSTGRES_PORT", "5432")),
        "dbname": os.getenv("POSTGRES_DB", "waterguard"),
        "user": os.getenv("POSTGRES_USER", "waterguard"),
        "password": os.getenv("POSTGRES_PASSWORD", ""),
    }


def parse_topic(topic: str):
    parts = topic.split("/")

    if (
        len(parts) == 4
        and parts[0] == "v1"
        and parts[2] == "telemetry"
    ):
        return parts[1], parts[3]

    return None


def refuse(conn, topic: str, reason: str, payload: str) -> None:
    conn.execute(
        """
        INSERT INTO rejected_messages (topic, reason, payload)
        VALUES (%s, %s, %s)
        """,
        (topic, reason, payload),
    )
    log.warning("REFUSED %s — %s", topic, reason)


def store(conn, msg: SensorMessage) -> str:
    cursor = conn.execute(
        """
        INSERT INTO measurements
              (sensor_id, quantity, value, unit, quality, sequence, session,
               measurement_date)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (session, sensor_id, sequence) DO NOTHING
        """,
        (
            msg.sensor_id,
            msg.quantity,
            msg.value,
            msg.unit,
            msg.quality,
            msg.sequence,
            msg.session,
            msg.measurement_date,
        ),
    )

    return "stored" if cursor.rowcount == 1 else "duplicate ignored"


def handle_message(conn, topic: str, payload: bytes) -> None:
    text = payload.decode("utf-8", errors="replace")

    parsed = parse_topic(topic)

    if parsed is None:
        refuse(conn, topic, "invalid topic", text)
        return

    _environment, sensor_topic = parsed

    try:
        data = json.loads(text)
    except json.JSONDecodeError as error:
        refuse(
            conn,
            topic,
            f"payload is not JSON ({error.msg})",
            text,
        )
        return

    try:
        msg = SensorMessage(**data)
    except ValidationError as error:
        refuse(
            conn,
            topic,
            f"Pydantic validation: {error.errors()[0]['msg']}",
            text,
        )
        return

    if msg.sensor_id != sensor_topic:
        refuse(
            conn,
            topic,
            f"identity: topic='{sensor_topic}' != payload='{msg.sensor_id}'",
            text,
        )
        return

    result = store(conn, msg)

    log.info(
        "%s — %s %s sequence=%s value=%s %s",
        result,
        msg.sensor_id,
        msg.quantity,
        msg.sequence,
        msg.value,
        msg.unit,
    )


def on_connect(client, userdata, flags, reason_code, properties):
    if not reason_code.is_failure:
        client.subscribe("v1/+/telemetry/+", qos=1)
        log.info(
            "Connected to broker — subscribed to v1/+/telemetry/+ (QoS 1)"
        )
    else:
        log.error("Broker connection refused: %s", reason_code)


def on_message(client, userdata, message):
    handle_message(userdata["conn"], message.topic, message.payload)


def main() -> None:
    with psycopg.connect(**connection_params(), autocommit=True) as conn:
        # Same SQL files as the postgres service at first startup: also creates
        # the tables on a database volume that existed before them.
        for sql_file in sorted(DB_INIT.glob("*.sql")):
            conn.execute(sql_file.read_text(encoding="utf-8"))
        log.info(
            "PostgreSQL schema ready (measurements, rejected_messages)"
        )

        client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id="ingestion",
        )
        client.user_data_set({"conn": conn})
        client.on_connect = on_connect
        client.on_message = on_message
        client.connect(MQTT_HOST, MQTT_PORT, keepalive=30)

        log.info(
            "Ingestion running on %s:%s — Ctrl+C to stop",
            MQTT_HOST,
            MQTT_PORT,
        )

        try:
            client.loop_forever()
        except KeyboardInterrupt:
            log.info("Ingestion stopped")


if __name__ == "__main__":
    main()