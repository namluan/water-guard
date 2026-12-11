"""Lance la simulation WG-20 une fois et écrit les mesures des 11 capteurs dans un CSV.

    python simulation/scripts/export_results.py                       # régime normal -> wg20_results.csv
    python simulation/scripts/export_results.py --leak-node J1 \
        --leak-diameter 0.016 --leak-start 8 --output wg20_fuite_results.csv   # fuite à J1 à partir de 08:00 (WG-35)
"""
import argparse
import csv
import json
import math
from pathlib import Path

from epyt_flow.simulation import ScenarioSimulator
from epyt_flow.simulation.events import AbruptLeakage

SIMULATION_DIR = Path(__file__).resolve().parents[1]
SENSORS_FILE = SIMULATION_DIR / "config" / "sensors.json"
RESULTS_DIR = SIMULATION_DIR / "results"
DURATION_S = 24 * 3600
EN_CMH = 8  # code EPANET des débits en m³/h


def tank_area(inp_file: Path, tank_id: str) -> float:
    """Surface de la section d'un réservoir cylindrique lue dans la section [TANKS] du .inp.

    Colonnes de [TANKS] : ID, Elevation, InitLevel, MinLevel, MaxLevel, Diameter, ...
    """
    in_tanks = False
    for line in inp_file.read_text(encoding="utf-8").splitlines():
        line = line.split(";")[0].strip()
        if line.startswith("["):
            in_tanks = line.upper() == "[TANKS]"
        elif in_tanks and line:
            fields = line.split()
            if fields[0] == tank_id:
                diameter = float(fields[5])
                return math.pi * (diameter / 2) ** 2
    raise ValueError(f"Réservoir {tank_id} introuvable dans {inp_file.name}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", default="wg20_results.csv", help="nom du CSV écrit dans simulation/results")
    parser.add_argument("--leak-node", default=None, help="jonction où placer une fuite (J0 à J4) ; sans option : pas de fuite")
    parser.add_argument("--leak-diameter", type=float, default=0.016, help="diamètre du trou de fuite, en m (défaut : 16 mm)")
    parser.add_argument("--leak-start", type=float, default=8.0, help="heure simulée du début de la fuite (défaut : 8 h)")
    return parser.parse_args()


def output_file(name: str) -> Path:
    """CSV de sortie, toujours dans simulation/results : seul le nom de fichier de l'option est gardé."""
    name = Path(name).name
    if not name.endswith(".csv"):
        raise SystemExit(f"le fichier de sortie doit être un .csv : {name}")
    return RESULTS_DIR / name


def main() -> None:
    args = parse_args()
    out = output_file(args.output)
    config = json.loads(SENSORS_FILE.read_text(encoding="utf-8"))
    inp_file = SIMULATION_DIR / config["network_file"]
    interval = config["sampling_interval_seconds"]

    # Capteurs groupés par grandeur, dans l'ordre du fichier : l'emplacement n° k d'une
    # grandeur donne la colonne n° k du tableau de résultats de cette grandeur.
    sensors = {"pressure": [], "flow": [], "level": []}
    for sensor in config["sensors"]:
        sensors[sensor["quantity"]].append(sensor)

    with ScenarioSimulator(f_inp_in=str(inp_file)) as sim:
        if args.leak_node is not None:
            # EPyT-Flow ne calcule les fuites qu'en m³/h : le réseau est converti (EPANET garde les
            # mêmes grandeurs physiques), et les débits sont remis en L/s à l'écriture du CSV.
            sim.set_general_parameters(flow_units_id=EN_CMH)
        sim.set_general_parameters(
            simulation_duration=DURATION_S,
            hydraulic_time_step=interval,
            reporting_time_step=interval,
        )
        sim.set_pressure_sensors(sensor_locations=[s["location"] for s in sensors["pressure"]])
        sim.set_flow_sensors(sensor_locations=[s["location"] for s in sensors["flow"]])
        sim.set_tank_sensors(sensor_locations=[s["location"] for s in sensors["level"]])
        if args.leak_node is not None:
            # Fuite brutale à une jonction, du début indiqué jusqu'à la fin de la simulation (WG-35)
            sim.add_leakage(
                AbruptLeakage(
                    link_id=None,
                    node_id=args.leak_node,
                    diameter=args.leak_diameter,
                    start_time=int(args.leak_start * 3600),
                    end_time=DURATION_S,
                )
            )
        scada_data = sim.run_simulation()

    columns = {
        "pressure": scada_data.get_data_pressures(),  # mH2O
        "flow": scada_data.get_data_flows() / (3.6 if args.leak_node is not None else 1),  # L/s
        "level": scada_data.get_data_tanks_water_volume(),  # m³, converti en m ci-dessous
    }

    values = {}  # sensor_id -> liste des valeurs, une par pas de temps
    for quantity, group in sensors.items():
        for k, sensor in enumerate(group):
            column = columns[quantity][:, k]
            if quantity == "level":
                column = column / tank_area(inp_file, sensor["location"])
            values[sensor["sensor_id"]] = column

    sensor_ids = [s["sensor_id"] for s in config["sensors"]]
    n_steps = len(values[sensor_ids[0]])
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["time_s", *sensor_ids])
        for t in range(n_steps):
            writer.writerow([t * interval, *(f"{values[sid][t]:.4f}" for sid in sensor_ids)])
    print(f"{n_steps} pas x {len(sensor_ids)} capteurs écrits dans {out.relative_to(SIMULATION_DIR.parent)}")


if __name__ == "__main__":
    main()
