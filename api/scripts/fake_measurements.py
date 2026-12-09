"""Fausses mesures pour développer l'API et le dashboard sans l'ingestion (WG-24).

Insère une mesure par capteur à chaque période, au format du README, dans la table
`measurements`. Les valeurs suivent le régime normal du réseau WG-20 avec un petit bruit.
À supprimer quand l'ingestion MQTT -> PostgreSQL fonctionnera.

Lancement (depuis le dossier api/) :
    python -m scripts.fake_measurements            # une mesure par capteur toutes les 10 s
    python -m scripts.fake_measurements --period 2 # plus rapide pour tester
"""

import argparse
import asyncio
import random
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import asyncpg

from app.config import database_url
from app.sensors import SENSORS

SQL_TABLE = Path(__file__).resolve().parents[2] / "db" / "init" / "001_measurements.sql"

# Régime normal du réseau WG-20 (pressions en mH2O, débits en L/s, niveau en m)
NORMAL = {
    "PRES-01": 39.87, "PRES-02": 37.65, "PRES-03": 34.14, "PRES-04": 38.65, "PRES-05": 35.14,
    "FLOW-01": 10.0, "FLOW-02": 5.0, "FLOW-03": 3.0, "FLOW-04": 5.0, "FLOW-05": 3.0,
    "LEVEL-01": 10.0,
}
NOISE = {"pressure": 0.05, "flow": 0.1, "level": 0.002}
LEVEL_DROP_PER_HOUR = 0.0287  # le réservoir non réalimenté perd 0,688 m en 24 h (WG-20)


async def main(period: float, sim_step: int, start: datetime) -> None:
    """Crée la table si besoin, puis insère une mesure par capteur toutes les `period` secondes.

    Chaque tour fait avancer le temps simulé de `sim_step` secondes et le numéro de séquence
    de 1. Une nouvelle session (UUID) est tirée à chaque lancement du script.
    """
    conn = await asyncpg.connect(database_url())
    await conn.execute(SQL_TABLE.read_text(encoding="utf-8"))
    session = uuid.uuid4()
    # Reprend après la dernière mesure en base, pour que le temps simulé avance toujours
    last = await conn.fetchval("SELECT max(measurement_date) FROM measurements")
    sim_time = last + timedelta(seconds=sim_step) if last else start
    sequence = 0
    print(f"Session {session} : {len(SENSORS)} capteurs, une mesure toutes les {period} s (Ctrl+C pour arrêter)")
    try:
        while True:
            hours = (sim_time - start).total_seconds() / 3600 % 24  # réservoir remis à 10 m chaque jour simulé
            rows = []
            for sensor_id, (quantity, unit) in SENSORS.items():
                base = NORMAL[sensor_id]
                if quantity == "level":
                    base -= LEVEL_DROP_PER_HOUR * hours
                value = round(base + random.gauss(0, NOISE[quantity]), 3)
                rows.append((sensor_id, quantity, value, unit, "GOOD", sequence, session, sim_time))
            await conn.executemany(
                """INSERT INTO measurements
                   (sensor_id, quantity, value, unit, quality, sequence, session, measurement_date)
                   VALUES ($1, $2, $3, $4, $5, $6, $7, $8)""",
                rows,
            )
            print(f"seq {sequence} - {sim_time:%Y-%m-%d %H:%M:%S}Z - {len(rows)} mesures")
            sequence += 1
            sim_time += timedelta(seconds=sim_step)
            await asyncio.sleep(period)
    finally:
        await conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--period", type=float, default=10, help="secondes réelles entre deux mesures (défaut 10)")
    parser.add_argument("--sim-step", type=int, default=300, help="secondes de temps simulé par mesure (défaut 300, pas de WG-20)")
    args = parser.parse_args()
    start = datetime(2026, 1, 5, tzinfo=timezone.utc)
    try:
        asyncio.run(main(args.period, args.sim_step, start))
    except KeyboardInterrupt:
        print("Arrêt.")
