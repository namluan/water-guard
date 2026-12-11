import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]
LABELS = ("fuite", "rupture", "incoherente")


def read_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def example(label):
    return read_json(f"docs/exemples/scenario-{label}.json")


SCHEMA = read_json("docs/schemas/scenario-1.0.schema.json")
VALIDATOR = Draft202012Validator(SCHEMA)


def test_schema_and_sensor_catalog():
    Draft202012Validator.check_schema(SCHEMA)
    config = read_json("simulation/config/sensors.json")
    expected = {sensor["sensor_id"] for sensor in config["sensors"]}
    allowed = SCHEMA["properties"]["sensor_ids"]["items"]["enum"]
    assert set(allowed) == expected


@pytest.mark.parametrize("label", LABELS)
def test_example(label):
    scenario = example(label)
    VALIDATOR.validate(scenario)
    assert scenario["label"] == label


def test_distinct_trials():
    scenarios = [example(label) for label in LABELS]
    assert len({s["scenario_id"] for s in scenarios}) == len(scenarios)


def test_normal_without_injection():
    normal = dict(
        example("rupture"), label="normal", anomaly_type=None,
        sensor_ids=[], start_step=None, duration_steps=0,
    )
    VALIDATOR.validate(normal)
    for key, value in {
        "anomaly_type": "silence_total", "start_step": 0,
        "duration_steps": 1, "sensor_ids": ["PRES-01"],
    }.items():
        assert not VALIDATOR.is_valid({**normal, key: value})


@pytest.mark.parametrize(
    "key",
    ["schema_version", "scenario_id", "seed", "anomaly_type",
     "sensor_ids", "start_step", "duration_steps", "label"],
)
def test_required_field(key):
    scenario = example("fuite")
    del scenario[key]
    assert not VALIDATOR.is_valid(scenario)


@pytest.mark.parametrize(
    ("label", "change"),
    [
        ("fuite", {"label": "rupture"}),
        ("fuite", {"sensor_ids": ["PRES-01"]}),
        ("fuite", {"sensor_ids": ["PRES-01", "PRES-01"]}),
        ("rupture", {"sensor_ids": []}),
        ("rupture", {"sensor_ids": ["J1"]}),
        ("rupture", {"start_step": -1}),
        ("rupture", {"start_step": None}),
        ("rupture", {"duration_steps": 0}),
        ("rupture", {"duration_steps": 1.5}),
        ("rupture", {"seed": -1}),
        ("incoherente", {"sensor_ids": ["PRES-01", "PRES-02"]}),
        ("incoherente", {"label": "observation_insuffisante"}),
        ("incoherente", {"anomaly_type": "inconnu"}),
        ("incoherente", {"prediction": "fuite"}),
    ],
)
def test_rejected_annotation(label, change):
    assert not VALIDATOR.is_valid({**example(label), **change})


@pytest.mark.parametrize(
    ("label", "variant", "sensors"),
    [
        ("fuite", "fuite_progressive", ["PRES-01", "FLOW-01"]),
        ("rupture", "silence_total", ["LEVEL-01"]),
        ("rupture", "pertes_intermittentes", ["PRES-01", "PRES-02"]),
        ("incoherente", "saut", ["PRES-01"]),
        ("incoherente", "derive_lente", ["PRES-01"]),
        ("incoherente", "valeur_impossible", ["PRES-01"]),
    ],
)
def test_other_variants(label, variant, sensors):
    scenario = example(label)
    scenario.update(anomaly_type=variant, sensor_ids=sensors, start_step=0, duration_steps=1)
    VALIDATOR.validate(scenario)
