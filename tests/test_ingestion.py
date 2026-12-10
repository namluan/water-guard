from pathlib import Path

from ingestion.subscriber import handle_message, parse_topic


EXAMPLES = Path("docs/exemples")


class FakeConnection:
    def __init__(self):
        self.queries = []

    def execute(self, sql, params=None):
        self.queries.append((sql.strip().split()[0].upper(), params))

        class Cursor:
            rowcount = 1

        return Cursor()


def test_parse_topic_valid():
    assert parse_topic("v1/dev/telemetry/P03") == ("dev", "P03")


def test_parse_topic_invalid():
    assert parse_topic("v1/dev/status/P03") is None
    assert parse_topic("v1/telemetry/P03") is None


def test_good_message_stored():
    connection = FakeConnection()
    payload = (EXAMPLES / "message-good.json").read_bytes()

    handle_message(
        connection,
        "v1/dev/telemetry/P03",
        payload,
    )

    assert [
        operation for operation, _ in connection.queries
    ] == ["INSERT"]


def test_non_json_payload_refused():
    connection = FakeConnection()

    handle_message(
        connection,
        "v1/dev/telemetry/P03",
        b"oops",
    )

    assert connection.queries[0][1][1].startswith(
        "payload is not JSON"
    )


def test_incoherent_unit_refused():
    connection = FakeConnection()
    payload = (EXAMPLES / "message-invalide.json").read_bytes()

    handle_message(
        connection,
        "v1/dev/telemetry/P03",
        payload,
    )

    assert connection.queries[0][1][1].startswith(
        "Pydantic validation"
    )


def test_identity_refused():
    connection = FakeConnection()
    payload = (EXAMPLES / "message-usurpe.json").read_bytes()

    handle_message(
        connection,
        "v1/dev/telemetry/P03",
        payload,
    )

    assert connection.queries[0][1][1].startswith("identity")