import json
import random
import sys
from datetime import datetime, timezone

import paho.mqtt.client as mqtt


TOPIC = "v1/dev/telemetry/P03"


def main() -> None:
    if sys.argv[1] == "raw":
        payload = sys.argv[2].encode()
    else:
        with open(sys.argv[1], encoding="utf-8") as file:
            data = json.load(file)

        if "--now" in sys.argv:
            data["ts"] = (
                datetime.now(timezone.utc)
                .isoformat(timespec="seconds")
                .replace("+00:00", "Z")
            )
            data["seq"] = random.randint(1, 999_999)

        payload = json.dumps(data).encode()

    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id="demo-tool",
    )
    client.connect("localhost", 1883)
    client.publish(TOPIC, payload, qos=1).wait_for_publish()
    client.disconnect()

    print(f"published on {TOPIC}")


if __name__ == "__main__":
    main()