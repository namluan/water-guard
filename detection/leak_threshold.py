"""POC détection : règle de seuil pour les fuites.

Règle : si le débit d'un capteur dépasse son seuil pendant N pas consécutifs,
on lève une alerte « fuite suspectée » sur ce capteur. Seuils et N : seuils.json.

Lancement (depuis la racine du dépôt) :
    python detection/leak_threshold.py                                   # régime normal
    python detection/leak_threshold.py --results wg20_fuite_results.csv  # fuite à J1, 08:00
"""

import argparse
import csv
import json
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = REPO_ROOT / "simulation" / "results"
DEFAULT_CONFIG = Path(__file__).with_name("seuils.json")
SIM_START = datetime(2026, 1, 5, tzinfo=timezone.utc)  # même départ que le simulateur


@dataclass
class LeakAlert:
    sensor_id: str
    started_at: datetime   # premier pas au-dessus du seuil
    detected_at: datetime  # pas où l'alerte est levée (N-ième pas au-dessus)
    value: float           # débit au moment de l'alerte, en L/s
    threshold: float       # seuil dépassé, en L/s


def detect_leaks(steps, flow_max: dict[str, float], consecutive_steps: int) -> list[LeakAlert]:
    """Applique la règle de seuil à une suite de pas de temps.

    `steps` : suite de (date, {sensor_id: valeur}), dans l'ordre chronologique.
    Une valeur absente ou None (mesure BAD) remet le compteur du capteur à zéro.
    Une seule alerte par dépassement : il faut repasser sous le seuil pour en lever une autre.
    """
    above = {sensor_id: 0 for sensor_id in flow_max}  # pas consécutifs au-dessus du seuil
    started = {}
    alerts = []
    for date, values in steps:
        for sensor_id, threshold in flow_max.items():
            value = values.get(sensor_id)
            if value is None or value <= threshold:
                above[sensor_id] = 0
                continue
            if above[sensor_id] == 0:
                started[sensor_id] = date
            above[sensor_id] += 1
            if above[sensor_id] == consecutive_steps:
                alerts.append(LeakAlert(sensor_id, started[sensor_id], date, value, threshold))
    return alerts


def load_config(path: Path = DEFAULT_CONFIG) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def read_results(path: Path, start: datetime = SIM_START):
    """Lit un CSV de simulation/results et renvoie les pas au format de detect_leaks."""
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            date = start + timedelta(seconds=int(row.pop("time_s")))
            yield date, {sensor_id: float(cell) if cell else None for sensor_id, cell in row.items()}


def main() -> None:
    parser = argparse.ArgumentParser(description="Règle de seuil fuite sur un CSV de simulation")
    parser.add_argument("--results", default="wg20_results.csv", help="nom d'un CSV de simulation/results")
    args = parser.parse_args()

    files = {path.name: path for path in RESULTS_DIR.glob("*.csv")}
    if args.results not in files:
        raise SystemExit(f"fichier inconnu '{args.results}', choisir parmi : {', '.join(sorted(files))}")

    config = load_config()
    n = config["consecutive_steps"]
    print(f"Règle : débit > seuil pendant {n} pas consécutifs ({n * 5} min) → fuite suspectée")
    print(f"Données : {args.results}\n")

    alerts = detect_leaks(read_results(files[args.results]), config["flow_max"], n)
    for a in alerts:
        print(
            f"FUITE SUSPECTÉE  {a.sensor_id}  {a.value:.2f} L/s > seuil {a.threshold:.1f} L/s  "
            f"(dépassement depuis {a.started_at:%d/%m %H:%M}, alerte à {a.detected_at:%H:%M})"
        )
    print(f"\n{len(alerts)} alerte(s)." if alerts else "Aucune fuite détectée.")


if __name__ == "__main__":
    main()
