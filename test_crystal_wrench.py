# test_crystal_wrench.py
import crystal_wrench as cw

ROWS = cw.load_history()


def test_history_has_120_cars_and_26_breakdowns():
    assert len(ROWS) == 120
    assert sum(r["broke_down"] for r in ROWS) == 26


def test_rule_side_uses_the_real_80_percent_rule():
    row = {"car_id": "X", "odometer_km": 50000.0, "km_since_service": 12000.0}
    assert cw.rule_flags(row) is True                       # exactly 80% of 15,000 km
    assert cw.rule_flags({**row, "km_since_service": 11999.0}) is False


def test_scores_stay_between_0_and_100_and_are_ranked():
    scored = cw.score_all(ROWS)
    assert all(0 <= c["risk"] <= 100 for c in scored)
    assert [c["risk"] for c in scored] == sorted((c["risk"] for c in scored), reverse=True)


def test_mileage_and_age_are_reported_as_no_signal():
    useful = {t["factor"]: t["useful"] for t in cw.factor_table(ROWS)}
    assert useful["odometer_km"] is False and useful["age_years"] is False
    assert useful["km_since_service"] is True


def test_impossible_rows_are_flagged():
    flagged = {c["car_id"] for c in cw.score_all(ROWS) if c["data_issue"]}
    assert flagged == {"VOS-1032", "VOS-1130", "VOS-1479", "VOS-1633"}
