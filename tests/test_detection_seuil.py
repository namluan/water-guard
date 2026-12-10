from datetime import datetime, timedelta, timezone

from detection.leak_threshold import RESULTS_DIR, detect_leaks, load_config, read_results


CONFIG = load_config()
T0 = datetime(2026, 1, 5, tzinfo=timezone.utc)


def run(flows: list[float | None], n: int = 3) -> list:
    """Un seul capteur (FLOW-01, seuil 12 L/s), un pas de 5 min par valeur."""
    steps = [(T0 + timedelta(minutes=5 * i), {"FLOW-01": v}) for i, v in enumerate(flows)]
    return detect_leaks(steps, {"FLOW-01": 12.0}, n)


def test_regime_normal_aucune_alerte():
    steps = read_results(RESULTS_DIR / "wg20_results.csv")
    assert detect_leaks(steps, CONFIG["flow_max"], CONFIG["consecutive_steps"]) == []


def test_fuite_j1_detectee_sur_flow_01_et_flow_02():
    steps = read_results(RESULTS_DIR / "wg20_fuite_results.csv")
    alerts = detect_leaks(steps, CONFIG["flow_max"], CONFIG["consecutive_steps"])

    assert [a.sensor_id for a in alerts] == ["FLOW-01", "FLOW-02"]
    for a in alerts:
        assert a.started_at == T0 + timedelta(hours=8)                # début de la fuite
        assert a.detected_at == T0 + timedelta(hours=8, minutes=10)   # 3e pas au-dessus


def test_pic_isole_ignore():
    assert run([10, 15, 10, 15, 15, 10]) == []


def test_alerte_au_troisieme_pas_et_une_seule_fois():
    alerts = run([10, 14, 14, 14, 14, 14])
    assert len(alerts) == 1
    assert alerts[0].started_at == T0 + timedelta(minutes=5)
    assert alerts[0].detected_at == T0 + timedelta(minutes=15)


def test_nouvelle_alerte_apres_retour_sous_le_seuil():
    assert len(run([14, 14, 14, 10, 14, 14, 14])) == 2


def test_mesure_bad_remet_le_compteur_a_zero():
    assert run([14, 14, None, 14, 14]) == []


def test_valeur_egale_au_seuil_ne_compte_pas():
    assert run([12, 12, 12, 12]) == []
