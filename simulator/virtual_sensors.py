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
CONFIG_DIR = REPO_ROOT / "simulation" / "config"
RESULTS_DIR = REPO_ROOT / "simulation" / "results"
DEFAULT_SENSORS = CONFIG_DIR / "sensors.json"
DEFAULT_RESULTS = RESULTS_DIR / "wg20_results.csv"
DEFAULT_START = "2026-01-05T00:00:00Z"  # date de départ du temps simulé


def parse_utc(text: str) -> datetime:
    """Lit une date du type 2026-01-05T00:00:00Z et la renvoie en UTC"""
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def data_file(folder: Path, pattern: str, name: str) -> Path:
    """Fichier de `folder` dont le nom est donné en option (sensors.json, wg20_results.csv...).

    Le chemin est pris dans la liste des fichiers du dossier, jamais dans l'option elle-même :
    le script ne lit rien en dehors de simulation/config et simulation/results.
    """
    files = {path.name: path for path in folder.glob(pattern)}
    wanted = Path(name).name
    if wanted not in files:
        raise SystemExit(f"fichier inconnu '{wanted}' dans {folder.name}, choisir parmi : {', '.join(sorted(files))}")
    return files[wanted]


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


def session_start(start: datetime, index: int, n_steps: int, interval: int) -> datetime:
    """Date de départ de la session n° `index` (0, 1, 2...) avec --loop.

    Chaque session reprend là où la précédente s'est arrêtée : le temps simulé ne revient
    jamais en arrière, sinon l'historique trié par date mélangerait deux sessions.
    """
    return start + timedelta(seconds=index * n_steps * interval)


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


def publish_step(client, env: str, messages: list[dict]) -> None:
    """Publie les messages d'un pas (QoS 1) et attend leur envoi ; sans broker, les affiche."""
    pending = []
    for message in messages:
        topic = topic_for(env, message["sensor_id"])
        payload = json.dumps(message)
        if client is None:
            print(topic, payload)
        else:
            pending.append(client.publish(topic, payload, qos=1, retain=False))
    for info in pending:
        info.wait_for_publish(timeout=10)


def run_session(client, args: argparse.Namespace, sensors: list[dict], rows: list[dict], start: datetime, interval: int) -> None:
    """Rejoue une session : une nouvelle session (UUID), la séquence repart à 0."""
    n_steps = len(rows)
    delay = interval / args.speed  # secondes réelles entre deux pas
    session = str(uuid.uuid4())
    print(f"Session {session} : {n_steps} pas, {len(sensors)} capteurs, 1 pas toutes les {delay:g} s")
    next_tick = time.monotonic()
    for step, row in enumerate(rows):
        messages = [build_message(s, row[s["sensor_id"]], step, session, start, interval) for s in sensors]
        publish_step(client, args.env, messages)
        print(f"pas {step + 1}/{n_steps} : {len(messages)} messages ({messages[-1]['measurement_date']})")
        next_tick += delay  # horloge fixe : pas de dérive cumulée
        time.sleep(max(0.0, next_tick - time.monotonic()))


def replay(args: argparse.Namespace) -> None:
    """Rejoue les résultats pas à pas, à la vitesse demandée, puis s'arrête (ou recommence)."""
    sensors, interval = load_sensors(data_file(CONFIG_DIR, "*.json", args.sensors))
    rows = load_results(data_file(RESULTS_DIR, "*.csv", args.results))
    if args.steps is not None:
        rows = rows[: args.steps]
    start = parse_utc(args.start)
    client = None if args.dry_run else connect(args.host, args.port)

    try:
        index = 0
        while True:
            run_session(client, args, sensors, rows, session_start(start, index, len(rows), interval), interval)
            if not args.loop:
                break
            index += 1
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
        help="vitesse de rejeu : 300 = 1 s réelle par pas de 5 min simulées (défaut), 30 = 10 s (spec WG-14), 1 = temps réel",
    )
    parser.add_argument("--start", default=os.getenv("SIM_START", DEFAULT_START), help="date de départ du temps simulé (UTC, avec Z)")
    parser.add_argument("--sensors", default=DEFAULT_SENSORS.name, help="nom d'un fichier de simulation/config (défaut : sensors.json)")
    parser.add_argument("--results", default=DEFAULT_RESULTS.name, help="nom d'un CSV de simulation/results (défaut : wg20_results.csv)")
    parser.add_argument("--steps", type=int, default=None, help="nombre de pas à rejouer (défaut : tous)")
    parser.add_argument("--loop", action="store_true", help="recommence avec une nouvelle session à la fin, le temps simulé continue")
    parser.add_argument("--dry-run", action="store_true", help="affiche les messages sans se connecter au broker")
    return parser.parse_args()


if __name__ == "__main__":
    replay(parse_args())
