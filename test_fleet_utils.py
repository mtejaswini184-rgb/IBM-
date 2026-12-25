# test_fleet_utils.py
from fleet_utils import km_to_miles


def test_km_to_miles_divides_by_km_per_mile():
    assert abs(km_to_miles(100) - 62.137) < 0.001
    assert abs(km_to_miles(1.609344) - 1.0) < 1e-9
