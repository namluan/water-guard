"""Publish one test message on the broker (WG-24 demo).

    python tools/pub.py docs/exemples/message-good.json          # message as is
    python tools/pub.py docs/exemples/message-good.json --now    # new sequence and date: never a duplicate
    python tools/pub.py raw oops                                 # raw payload (not JSON)

The topic is always v1/dev/telemetry/PRES-03, so that message-usurpe.json
(sensor_id PRES-04) is refused by the identity check.
"""
import json
import os
import random
import sys
from datetime import datetime, timezone

import paho.mqtt.client as mqtt


TOPIC = "v1/dev/telemetry/PRES-03"
MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))


def main() -> None:
    if sys.argv[1] == "raw":
        payload = sys.argv[2].encode()
    else:
        with open(sys.argv[1], encoding="utf-8") as file:
            data = json.load(file)

        if "--now" in sys.argv:
            data["measurement_date"] = (
                datetime.now(timezone.utc)
                .isoformat(timespec="seconds")
                .replace("+00:00", "Z")
            )
            data["sequence"] = random.randint(1, 999_999)

        payload = json.dumps(data).encode()

    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id="demo-tool",
    )
    client.connect(MQTT_HOST, MQTT_PORT)
    client.loop_start()
    client.publish(TOPIC, payload, qos=1).wait_for_publish()
    client.loop_stop()
    client.disconnect()

    print(f"published on {TOPIC}")


if __name__ == "__main__":
    main()
