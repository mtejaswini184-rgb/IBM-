# test_km_wachter.py
from km_wachter import needs_service, wear_percent, SERVICE_INTERVAL_KM, WARN_AT_PERCENT


def test_almost_due_car_is_flagged():
    # A car at 14,900 of its 15,000 km window is about 99% worn and MUST be flagged.
    assert needs_service({"id": "VOS-4471", "odometer": 14900, "last_service_km": 0}) is True


def test_missing_reading_is_not_treated_as_zero():
    # A car with NO last-service reading must not be treated as fully worn.
    assert needs_service({"id": "VOS-7788", "odometer": 92000}) is False


def test_wear_is_true_division_not_floored():
    assert abs(wear_percent(14900, 15000) - 99.3333) < 0.001
    assert wear_percent(7500, 15000) == 50


def test_flag_threshold_is_80_percent_of_the_interval():
    # 12,000 of 15,000 km is exactly 80%: flagged. One km less: not flagged.
    assert needs_service({"id": "A", "odometer": 12000, "last_service_km": 0}) is True
    assert needs_service({"id": "B", "odometer": 11999, "last_service_km": 0}) is False


def test_rules_come_from_settings_cfg_with_original_values():
    assert SERVICE_INTERVAL_KM == 15000
    assert WARN_AT_PERCENT == 80

