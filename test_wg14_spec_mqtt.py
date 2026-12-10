import json
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker


schema = json.loads(
    Path("docs/schemas/message-1.0.schema.json").read_text(
        encoding="utf-8"
    )
)

validator = Draft202012Validator(
    schema,
    format_checker=FormatChecker(),
)


def valid_message():
    return {
        "schema_version": "1.0",
        "sensor_id": "P03",
        "quantity": "pression",
        "value": 3.2,
        "unit": "bar",
        "quality": "Good",
        "sequence": 1542,
        "session": "7f3c1a2e-9b4d-4e8a-8c1f-2d5b6a9e0c47",
        "measurement_date": "2026-12-03T14:02:05Z",
    }


def test_schema_is_valid():
    Draft202012Validator.check_schema(schema)


def test_valid_message_is_accepted():
    errors = list(validator.iter_errors(valid_message()))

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