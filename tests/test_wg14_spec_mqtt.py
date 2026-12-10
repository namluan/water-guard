import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker


SCHEMA_PATH = Path(__file__).resolve().parents[1] / "docs" / "schemas" / "message-1.0.schema.json"

schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))

validator = Draft202012Validator(
    schema,
    format_checker=FormatChecker(),
)


def valid_message():
    return {
        "schema_version": "1.0",
        "sensor_id": "PRES-03",
        "quantity": "pressure",
        "value": 34.14,
        "unit": "mH2O",
        "quality": "GOOD",
        "sequence": 1542,
        "session": "7f3c1a2e-9b4d-4e8a-8c1f-2d5b6a9e0c47",
        "measurement_date": "2026-01-05T08:15:00Z",
    }


def test_schema_is_valid():
    Draft202012Validator.check_schema(schema)


def test_valid_message_is_accepted():
    errors = list(validator.iter_errors(valid_message()))

    assert errors == [], errors


@pytest.mark.parametrize(
    ("sensor_id", "quantity", "value", "unit"),
    [("FLOW-01", "flow", 10.0, "L/s"), ("LEVEL-01", "level", 9.75, "m")],
)
def test_other_quantities_are_accepted(sensor_id, quantity, value, unit):
    message = valid_message()
    message.update(sensor_id=sensor_id, quantity=quantity, value=value, unit=unit)

    errors = list(validator.iter_errors(message))

    assert errors == [], errors


def test_bad_quality_requires_null_value():
    message = valid_message()
    message["quality"] = "BAD"

    errors = list(validator.iter_errors(message))

    assert errors != []


def test_invalid_measurement_is_accepted():
    message = valid_message()
    message["quality"] = "BAD"
    message["value"] = None

    errors = list(validator.iter_errors(message))

    assert errors == [], errors


def test_incompatible_unit_is_rejected():
    message = valid_message()
    message["unit"] = "L/s"

    errors = list(validator.iter_errors(message))

    assert errors != []


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("unit", "bar"),
        ("quantity", "pression"),
        ("quality", "good"),
        ("sensor_id", "P03"),
        ("measurement_date", "2026-01-05T09:15:00+01:00"),
    ],
)
def test_values_outside_readme_conventions_are_rejected(field, value):
    message = valid_message()
    message[field] = value

    errors = list(validator.iter_errors(message))

    assert errors != []


def test_missing_measurement_date_is_rejected():
    message = valid_message()
    del message["measurement_date"]

    errors = list(validator.iter_errors(message))

    assert errors != []


def test_invalid_uuid_is_rejected():
    message = valid_message()
    message["session"] = "7"

    errors = list(validator.iter_errors(message))

    assert errors != []
