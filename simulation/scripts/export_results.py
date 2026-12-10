import csv
import json
import math
from pathlib import Path

from epyt_flow.simulation import ScenarioSimulator

SIMULATION_DIR = Path(__file__).resolve().parents[1]
SENSORS_FILE = SIMULATION_DIR / "config" / "sensors.json"
OUTPUT_FILE = SIMULATION_DIR / "results" / "wg20_results.csv"
DURATION_S = 24 * 3600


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


def main() -> None:
    config = json.loads(SENSORS_FILE.read_text(encoding="utf-8"))
    inp_file = SIMULATION_DIR / config["network_file"]
    interval = config["sampling_interval_seconds"]

    # Capteurs groupés par grandeur, dans l'ordre du fichier : l'emplacement n° k d'une
    # grandeur donne la colonne n° k du tableau de résultats de cette grandeur.
    sensors = {"pressure": [], "flow": [], "level": []}
    for sensor in config["sensors"]:
        sensors[sensor["quantity"]].append(sensor)

    with ScenarioSimulator(f_inp_in=str(inp_file)) as sim:
        sim.set_general_parameters(
            simulation_duration=DURATION_S,
            hydraulic_time_step=interval,
            reporting_time_step=interval,
        )
        sim.set_pressure_sensors(sensor_locations=[s["location"] for s in sensors["pressure"]])
        sim.set_flow_sensors(sensor_locations=[s["location"] for s in sensors["flow"]])
        sim.set_tank_sensors(sensor_locations=[s["location"] for s in sensors["level"]])
        scada_data = sim.run_simulation()

    columns = {
        "pressure": scada_data.get_data_pressures(),  # mH2O
        "flow": scada_data.get_data_flows(),  # L/s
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
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_FILE.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["time_s", *sensor_ids])
        for t in range(n_steps):
            writer.writerow([t * interval, *(f"{values[sid][t]:.4f}" for sid in sensor_ids)])
    print(f"{n_steps} pas x {len(sensor_ids)} capteurs écrits dans {OUTPUT_FILE.relative_to(SIMULATION_DIR.parent)}")


if __name__ == "__main__":
    main()
