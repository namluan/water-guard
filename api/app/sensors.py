"""Catalogue des capteurs (README, « Conventions de valeurs »)."""

# sensor_id -> (quantity, unit)
SENSORS: dict[str, tuple[str, str]] = {
    **{f"PRES-0{i}": ("pressure", "mH2O") for i in range(1, 6)},
    **{f"FLOW-0{i}": ("flow", "L/s") for i in range(1, 6)},
    "LEVEL-01": ("level", "m"),
}
