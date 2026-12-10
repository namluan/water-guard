"""Tests de WG-22 : les messages respectent les conventions de valeurs du README."""

import json
import re
import sys
import uuid
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import virtual_sensors as vs  # noqa: E402

UNITS = {"pressure": "mH2O", "flow": "L/s", "level": "m"}
SENSOR_ID = re.compile(r"^(PRES-0[1-5]|FLOW-0[1-5]|LEVEL-01)$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
FIELDS = {"schema_version", "sensor_id", "quantity", "value", "unit", "quality", "sequence", "session", "measurement_date"}

SENSORS, INTERVAL = vs.load_sensors(vs.DEFAULT_SENSORS)
ROWS = vs.load_results(vs.DEFAULT_RESULTS)
START = vs.parse_utc(vs.DEFAULT_START)
SESSION = str(uuid.uuid4())


def messages_for(step: int) -> list[dict]:
    return [vs.build_message(s, ROWS[step][s["sensor_id"]], step, SESSION, START, INTERVAL) for s in SENSORS]


def test_les_donnees_couvrent_tous_les_capteurs():
    assert len(SENSORS) == 11
    assert len(ROWS) == 289  # 24 h au pas de 5 min, instant 0 compris
    for sensor in SENSORS:
        assert sensor["sensor_id"] in ROWS[0]


def test_un_message_a_les_9_champs_de_la_convention():
    for message in messages_for(0):
        assert set(message) == FIELDS
        assert message["schema_version"] == "1.0"


def test_unites_noms_et_qualite_conformes():
    for message in messages_for(5):
        assert SENSOR_ID.match(message["sensor_id"])
        assert message["unit"] == UNITS[message["quantity"]]
        assert message["quality"] == "GOOD"
        assert isinstance(message["value"], float)


def test_aucune_ecriture_interdite():
    # README : jamais bar, mbar, m3/h, pression, good, J0 dans un message
    texte = json.dumps(messages_for(0))
    for interdit in ['"bar"', '"mbar"', '"m3/h"', '"pression"', '"good"', "J0", "P0", "T1"]:
        assert interdit not in texte


def test_date_en_utc_avec_z_dans_le_temps_simule():
    assert messages_for(0)[0]["measurement_date"] == "2026-01-05T00:00:00Z"
    assert messages_for(1)[0]["measurement_date"] == "2026-01-05T00:05:00Z"
    assert messages_for(288)[0]["measurement_date"] == "2026-01-06T00:00:00Z"
    for message in messages_for(3):
        assert DATE.match(message["measurement_date"])


def test_sequence_et_session():
    for step in (0, 1, 2, 100):
        for message in messages_for(step):
            assert message["sequence"] == step
            assert message["session"] == SESSION
            uuid.UUID(message["session"])  # lève une erreur si ce n'est pas un UUID


def test_case_vide_donne_une_mesure_bad_avec_valeur_nulle():
    message = vs.build_message(SENSORS[0], "", 7, SESSION, START, INTERVAL)
    assert message["value"] is None
    assert message["quality"] == "BAD"


def test_valeurs_du_regime_normal():
    first = {m["sensor_id"]: m["value"] for m in messages_for(0)}
    last = {m["sensor_id"]: m["value"] for m in messages_for(288)}
    assert first["LEVEL-01"] == pytest.approx(10.0, abs=0.01)
    assert last["LEVEL-01"] == pytest.approx(9.312, abs=0.01)  # niveau final annoncé par WG-20
    assert [first[f"FLOW-0{i}"] for i in range(1, 6)] == pytest.approx([10, 5, 3, 5, 3], abs=0.01)
    assert all(v > 0 for v in first.values())


def test_total_de_messages_3179():
    assert sum(len(messages_for(step)) for step in range(len(ROWS))) == 3179  # chiffre de WG-20


def test_topic_de_telemetrie():
    assert vs.topic_for("dev", "PRES-01") == "v1/dev/telemetry/PRES-01"


def test_en_boucle_le_temps_simule_continue():
    # La session 2 reprend après la dernière date de la session 1, jamais au 05/01 à 00:00
    n_steps = len(ROWS)
    first = vs.session_start(START, 0, n_steps, INTERVAL)
    second = vs.session_start(START, 1, n_steps, INTERVAL)
    last_of_first = first + vs.timedelta(seconds=(n_steps - 1) * INTERVAL)
    assert first == START
    assert second > last_of_first
    assert second - last_of_first == vs.timedelta(seconds=INTERVAL)


def test_seuls_les_fichiers_des_dossiers_de_simulation_sont_lus():
    assert vs.data_file(vs.CONFIG_DIR, "*.json", "sensors.json") == vs.DEFAULT_SENSORS
    # un chemin vers un autre dossier est ramené à son nom de fichier, puis refusé s'il n'y est pas
    assert vs.data_file(vs.RESULTS_DIR, "*.csv", "../../simulation/results/wg20_results.csv") == vs.DEFAULT_RESULTS
    with pytest.raises(SystemExit):
        vs.data_file(vs.CONFIG_DIR, "*.json", "../../.env")
