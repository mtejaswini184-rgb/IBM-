# test_fleet_report.py
from fleet_report import fleet_summary

SAMPLE = [
    {"id": "VOS-4471", "odometer": 14900, "last_service_km": 0},
    {"id": "VOS-2210", "odometer": 48400, "last_service_km": 45000},
]


def test_summary_counts_due_cars():
    # Only VOS-4471 is nearly worn, so exactly one car is due.
    assert fleet_summary(SAMPLE)["due"] == 1


def test_summary_survives_a_car_with_no_reading():
    # VOS-7788 has no "last_service_km" (see fleet_sample.json): must not crash, must not be due.
    fleet = SAMPLE + [{"id": "VOS-7788", "odometer": 92000}]
    s = fleet_summary(fleet)
    assert s["count"] == 3
    assert s["due"] == 1


def test_average_wear_excludes_unknown_cars_and_is_not_floored():
    fleet = [
        {"id": "A", "odometer": 14900, "last_service_km": 0},
        {"id": "B", "odometer": 3000, "last_service_km": 0},
        {"id": "VOS-7788", "odometer": 92000},
    ]
    # (14900/15000*100 + 3000/15000*100) / 2 = 59.666..., the unknown car is left out.
    assert abs(fleet_summary(fleet)["average_wear"] - 59.6667) < 0.001


def test_average_wear_is_none_when_every_reading_is_unknown():
    assert fleet_summary([{"id": "VOS-7788", "odometer": 92000}])["average_wear"] is None
