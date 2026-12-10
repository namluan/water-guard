import json
from pathlib import Path

from ingestion.subscriber import handle_message, parse_topic


EXAMPLES = Path(__file__).resolve().parents[1] / "docs" / "exemples"
TOPIC = "v1/dev/telemetry/PRES-03"


class FakeConnection:
    def __init__(self, rowcount=1):
        self.queries = []
        self.rowcount = rowcount

    def execute(self, sql, params=None):
        words = sql.split()
        # ("INSERT", table, params)
        self.queries.append((words[0].upper(), words[2], params))

        class Cursor:
            rowcount = self.rowcount

        return Cursor()


def run(payload: bytes, topic: str = TOPIC, rowcount: int = 1) -> FakeConnection:
    connection = FakeConnection(rowcount)
    handle_message(connection, topic, payload)
    return connection


def refusal_reason(connection: FakeConnection) -> str:
    _operation, table, params = connection.queries[0]
    assert table == "rejected_messages"
    return params[1]


def test_parse_topic_valid():
    assert parse_topic("v1/dev/telemetry/PRES-03") == ("dev", "PRES-03")


def test_parse_topic_invalid():
    assert parse_topic("v1/dev/status/PRES-03") is None
    assert parse_topic("v1/telemetry/PRES-03") is None


def test_good_message_stored():
    connection = run((EXAMPLES / "message-good.json").read_bytes())

    [(operation, table, params)] = connection.queries
    assert (operation, table) == ("INSERT", "measurements")
    # sensor_id, quantity, value, unit, quality, sequence
    assert params[:6] == ("PRES-03", "pressure", 34.14, "mH2O", "GOOD", 1542)


def test_bad_message_stored_with_null_value():
    connection = run((EXAMPLES / "message-bad.json").read_bytes())

    [(_operation, table, params)] = connection.queries
    assert table == "measurements"
    assert params[2] is None
    assert params[4] == "BAD"


def test_duplicate_is_not_refused():
    # QoS 1 duplicate: the database ignores it (ON CONFLICT DO NOTHING), nothing is refused
    connection = run((EXAMPLES / "message-good.json").read_bytes(), rowcount=0)

    assert [table for _, table, _ in connection.queries] == ["measurements"]


def test_non_json_payload_refused():
    connection = run(b"oops")

    assert refusal_reason(connection).startswith("payload is not JSON")


def test_invalid_topic_refused():
    connection = run((EXAMPLES / "message-good.json").read_bytes(), topic="v1/dev/status/PRES-03")

    assert refusal_reason(connection) == "invalid topic"


def test_incoherent_unit_refused():
    connection = run((EXAMPLES / "message-invalide.json").read_bytes())

    assert refusal_reason(connection).startswith("Pydantic validation")


def test_values_outside_readme_conventions_refused():
    message = json.loads((EXAMPLES / "message-good.json").read_text(encoding="utf-8"))

    for field, value in [("unit", "bar"), ("quality", "good"), ("sensor_id", "P03")]:
        connection = run(json.dumps({**message, field: value}).encode())

        assert refusal_reason(connection).startswith("Pydantic validation"), field


def test_identity_refused():
    connection = run((EXAMPLES / "message-usurpe.json").read_bytes())

    assert refusal_reason(connection).startswith("identity")
