"""
Lancement (depuis la racine du dépôt) :
    python simulator/virtual_sensors.py --dry-run --steps 2   # affiche les messages, sans broker
    python simulator/virtual_sensors.py                       # publie sur le broker (localhost:1883)
"""

import argparse
import csv
import json
import os
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SENSORS = REPO_ROOT / "simulation" / "config" / "sensors.json"
DEFAULT_RESULTS = REPO_ROOT / "simulation" / "results" / "wg20_results.csv"
DEFAULT_START = "2026-01-05T00:00:00Z"  # date de départ du temps simulé


def parse_utc(text: str) -> datetime:
    """Lit une date du type 2026-01-05T00:00:00Z et la renvoie en UTC"""
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def load_sensors(path: Path) -> tuple[list[dict], int]:
    """Renvoie la liste des capteurs et le pas de simulation lus dans sensors.json"""
    config = json.loads(path.read_text(encoding="utf-8"))
    return config["sensors"], config["sampling_interval_seconds"]


def load_results(path: Path) -> list[dict[str, str]]:
    """Lit le CSV de résultats : une ligne par pas de temps, une colonne par sensor_id"""
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def build_message(sensor: dict, cell: str, step: int, session: str, start: datetime, interval: int) -> dict:
    """Construit le message d'un capteur pour un pas de temps (format du README).

    Une case vide dans le CSV devient une mesure invalide : value = null et quality = BAD.
    """
    value = float(cell) if cell != "" else None
    date = start + timedelta(seconds=step * interval)
    return {
        "schema_version": "1.0",
        "sensor_id": sensor["sensor_id"],
        "quantity": sensor["quantity"],
        "value": value,
        "unit": sensor["unit"],
        "quality": "GOOD" if value is not None else "BAD",
        "sequence": step,  # un message par capteur et par pas : le pas est le compteur
        "session": session,
        "measurement_date": date.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def topic_for(env: str, sensor_id: str) -> str:
    """Topic de télémétrie d'un capteur (WG-14)."""
    return f"v1/{env}/telemetry/{sensor_id}"


def connect(host: str, port: int, attempts: int = 30):
    """Se connecte au broker, en réessayant : dans Docker, Mosquitto peut démarrer après nous."""
    import paho.mqtt.client as mqtt

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="virtual-sensors")
    for attempt in range(1, attempts + 1):
        try:
            client.connect(host, port, keepalive=30)
            client.loop_start()
            return client
        except OSError as exc:
            print(f"Broker {host}:{port} injoignable ({exc}), essai {attempt}/{attempts}", file=sys.stderr)
            time.sleep(2)
    raise SystemExit(f"Impossible de joindre le broker {host}:{port}")


def replay(args: argparse.Namespace) -> None:
    """Rejoue les résultats pas à pas, à la vitesse demandée, puis s'arrête (ou recommence)."""
    sensors, interval = load_sensors(Path(args.sensors))
    rows = load_results(Path(args.results))
    start = parse_utc(args.start)
    delay = interval / args.speed  # secondes réelles entre deux pas
    n_steps = len(rows) if args.steps is None else min(args.steps, len(rows))
    client = None if args.dry_run else connect(args.host, args.port)

    try:
        while True:
            session = str(uuid.uuid4())  # nouvelle session = la séquence repart à 0
            print(f"Session {session} : {n_steps} pas, {len(sensors)} capteurs, 1 pas toutes les {delay:g} s")
            next_tick = time.monotonic()
            for step in range(n_steps):
                pending = []
                for sensor in sensors:
                    message = build_message(sensor, rows[step][sensor["sensor_id"]], step, session, start, interval)
                    payload = json.dumps(message)
                    topic = topic_for(args.env, sensor["sensor_id"])
                    if client is None:
                        print(topic, payload)
                    else:
                        pending.append(client.publish(topic, payload, qos=1, retain=False))
                for info in pending:
                    info.wait_for_publish(timeout=10)
                print(f"pas {step + 1}/{n_steps} : {len(sensors)} messages ({message['measurement_date']})")
                next_tick += delay  # horloge fixe : pas de dérive cumulée
                time.sleep(max(0.0, next_tick - time.monotonic()))
            if not args.loop:
                break
    except KeyboardInterrupt:
        print("Arrêt.")
    finally:
        if client is not None:
            client.loop_stop()
            client.disconnect()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--host", default=os.getenv("MQTT_HOST", "localhost"), help="adresse du broker")
    parser.add_argument("--port", type=int, default=int(os.getenv("MQTT_PORT", "1883")), help="port du broker")
    parser.add_argument("--env", default=os.getenv("MQTT_ENV", "dev"), help="environnement du topic : dev ou prod")
    parser.add_argument(
        "--speed",
        type=float,
        default=float(os.getenv("REPLAY_SPEED", "300")),
        help="vitesse de rejeu : 300 = 1 s réelle par pas de 5 min simulées (défaut), 1 = temps réel",
    )
    parser.add_argument("--start", default=os.getenv("SIM_START", DEFAULT_START), help="date de départ du temps simulé (UTC, avec Z)")
    parser.add_argument("--sensors", default=os.getenv("SENSORS_FILE", str(DEFAULT_SENSORS)), help="fichier sensors.json")
    parser.add_argument("--results", default=os.getenv("RESULTS_FILE", str(DEFAULT_RESULTS)), help="CSV des résultats de simulation")
    parser.add_argument("--steps", type=int, default=None, help="nombre de pas à rejouer (défaut : tous)")
    parser.add_argument("--loop", action="store_true", help="recommence avec une nouvelle session à la fin")
    parser.add_argument("--dry-run", action="store_true", help="affiche les messages sans se connecter au broker")
    return parser.parse_args()


if __name__ == "__main__":
    replay(parse_args())
