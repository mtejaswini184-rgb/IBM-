"""Crystal Wrench: rank cars by breakdown risk and compare with the 80% service rule.

The rule side uses the real km_wachter.needs_service. The risk side is a small, readable
score (no machine learning) built from the columns that separate the cars that broke down
from the ones that did not in fleet_history.csv.
"""

import csv
import math
import os
import statistics

from km_wachter import needs_service

HISTORY_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fleet_history.csv")
FACTORS = ["odometer_km", "km_since_service", "avg_daily_km", "load_factor", "age_years"]

# Score layout (0-100): distance since last service is the strongest signal, workload second.
DISTANCE_MAX = 70
WORKLOAD_MAX = 30
STEP_START_KM = 9000        # risk starts to climb faster
STEP_JUMP_KM = 12000        # observed jump in breakdown rate (62% between 12,000 and 15,000 km)
STEP_END_KM = 15000


def load_history(path: str = HISTORY_PATH) -> list[dict]:
    """Read fleet_history.csv into a list of dicts with numeric values."""
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        for name in FACTORS + ["broke_down"]:
            row[name] = float(row[name])
        row["broke_down"] = int(row["broke_down"])
    return rows


def as_car(row: dict) -> dict:
    """Turn a history row into the car record that km_wachter understands."""
    return {
        "id": row["car_id"],
        "odometer": row["odometer_km"],
        "last_service_km": row["odometer_km"] - row["km_since_service"],
    }


def rule_flags(row: dict) -> bool:
    """Would the existing 80% rule (the real km_wachter code) flag this car?"""
    return needs_service(as_car(row))


def has_data_issue(row: dict) -> bool:
    """True for impossible rows: more km since service than the car has ever driven."""
    return row["km_since_service"] > row["odometer_km"]


def _auc(positive: list[float], negative: list[float]) -> float:
    """Chance that a random broken-down car scores higher than a random healthy one."""
    wins = sum((p > n) + 0.5 * (p == n) for p in positive for n in negative)
    return wins / (len(positive) * len(negative))


def factor_table(rows: list[dict]) -> list[dict]:
    """Compare broke-down vs healthy cars, one column at a time."""
    table = []
    for name in FACTORS:
        broke = [r[name] for r in rows if r["broke_down"]]
        ok = [r[name] for r in rows if not r["broke_down"]]
        pooled = math.sqrt(((len(broke) - 1) * statistics.variance(broke)
                            + (len(ok) - 1) * statistics.variance(ok)) / (len(rows) - 2))
        auc = _auc(broke, ok)
        table.append({
            "factor": name,
            "mean_broke": statistics.mean(broke),
            "mean_ok": statistics.mean(ok),
            "effect_size": (statistics.mean(broke) - statistics.mean(ok)) / pooled,
            "auc": auc,
            "useful": abs(auc - 0.5) >= 0.1,
        })
    return table


def ranges(rows: list[dict]) -> dict:
    """Smallest and largest observed value of the workload columns."""
    return {name: (min(r[name] for r in rows), max(r[name] for r in rows))
            for name in ("avg_daily_km", "load_factor")}


def distance_points(km_since_service: float) -> float:
    """0-70 points: slow climb to 9,000 km, faster to 12,000 km, then a jump."""
    km = max(km_since_service, 0)
    if km < STEP_START_KM:
        return km / STEP_START_KM * 15
    if km < STEP_JUMP_KM:
        return 15 + (km - STEP_START_KM) / (STEP_JUMP_KM - STEP_START_KM) * 15
    return 60 + min((km - STEP_JUMP_KM) / (STEP_END_KM - STEP_JUMP_KM), 1) * (DISTANCE_MAX - 60)


def workload_points(row: dict, limits: dict) -> float:
    """0-30 points: average of how busy the car is (km per day) and how hard (load factor)."""
    scaled = []
    for name in ("avg_daily_km", "load_factor"):
        lo, hi = limits[name]
        scaled.append((row[name] - lo) / (hi - lo))
    return sum(scaled) / len(scaled) * WORKLOAD_MAX


def score_all(rows: list[dict]) -> list[dict]:
    """Score every car and return them ranked, highest risk first."""
    limits = ranges(rows)
    scored = []
    for row in rows:
        dist = distance_points(row["km_since_service"])
        work = workload_points(row, limits)
        scored.append({
            **row,
            "distance_points": dist,
            "workload_points": work,
            "risk": dist + work,
            "rule_flag": rule_flags(row),
            "data_issue": has_data_issue(row),
        })
    scored.sort(key=lambda c: c["risk"], reverse=True)
    return scored


def compare_with_rule(scored: list[dict]) -> dict:
    """Put the 80% rule and the risk score side by side, at the same number of cars flagged."""
    total_broke = sum(c["broke_down"] for c in scored)
    flagged = [c for c in scored if c["rule_flag"]]
    top = scored[:len(flagged)]
    rule_caught = sum(c["broke_down"] for c in flagged)
    score_caught = sum(c["broke_down"] for c in top)
    missed_by_rule = [c for c in scored if c["broke_down"] and not c["rule_flag"]]
    missed_ranks = [i for i, c in enumerate(scored, 1) if c["broke_down"] and not c["rule_flag"]]
    quarter = len(scored) // 4
    return {
        "cars": len(scored),
        "breakdowns": total_broke,
        "base_rate": total_broke / len(scored),
        "rule_flagged": len(flagged),
        "rule_caught": rule_caught,
        "score_flagged": len(top),
        "score_caught": score_caught,
        "missed_by_rule": len(missed_by_rule),
        "missed_rank_best": min(missed_ranks),
        "missed_rank_worst": max(missed_ranks),
        "missed_but_in_score_top": sum(1 for c in missed_by_rule if c in top),
        "top_quarter_rate": sum(c["broke_down"] for c in scored[:quarter]) / quarter,
        "bottom_quarter_rate": sum(c["broke_down"] for c in scored[-quarter:]) / quarter,
        "score_auc": _auc([c["risk"] for c in scored if c["broke_down"]],
                          [c["risk"] for c in scored if not c["broke_down"]]),
    }


def watchlist_summary(scored: list[dict], top_n: int = 10, safe_n: int = 30) -> dict:
    """Among cars the 80% rule has NOT flagged: how do the riskiest and the safest groups fare?"""
    unflagged = [c for c in scored if not c["rule_flag"]]
    breakdowns = sum(c["broke_down"] for c in unflagged)
    top = unflagged[:top_n]
    safe = unflagged[-safe_n:]
    top_hits = sum(c["broke_down"] for c in top)
    return {
        "unflagged": len(unflagged),
        "unflagged_breakdowns": breakdowns,
        "base_rate": breakdowns / len(unflagged),
        "top_n": len(top),
        "top_hits": top_hits,
        "top_rate": top_hits / len(top),
        "safe_n": len(safe),
        "safe_hits": sum(c["broke_down"] for c in safe),
    }


def distance_curve(step_km: int = 500, max_km: int = 18000) -> list[list[float]]:
    """Points of the distance-since-service curve, for drawing it."""
    return [[km, distance_points(km)] for km in range(0, max_km + 1, step_km)]


def main() -> None:
    rows = load_history()
    scored = score_all(rows)
    comparison = compare_with_rule(scored)

    print("Which columns separate the cars that broke down?")
    print(f"  {'factor':<17}{'broke':>10}{'healthy':>10}{'effect':>8}{'AUC':>6}  verdict")
    for t in factor_table(rows):
        verdict = "predicts" if t["useful"] else "no signal"
        print(f"  {t['factor']:<17}{t['mean_broke']:>10.1f}{t['mean_ok']:>10.1f}"
              f"{t['effect_size']:>8.2f}{t['auc']:>6.2f}  {verdict}")

    print("\nTop 15 cars by risk (rule = would the 80% rule flag it?)")
    print(f"  {'car':<10}{'risk':>6}{'dist':>7}{'work':>7}  {'rule':<5}{'broke down':<11}")
    for c in scored[:15]:
        note = "  <- data issue" if c["data_issue"] else ""
        print(f"  {c['car_id']:<10}{c['risk']:>6.1f}{c['distance_points']:>7.1f}{c['workload_points']:>7.1f}"
              f"  {'YES' if c['rule_flag'] else 'no':<5}{'yes' if c['broke_down'] else 'no':<11}{note}")

    k = comparison
    print("\n80% rule vs risk score (same number of cars flagged)")
    print(f"  cars={k['cars']}  breakdowns={k['breakdowns']}  base rate={k['base_rate']:.0%}")
    print(f"  80% rule  flags {k['rule_flagged']} cars -> catches {k['rule_caught']} of {k['breakdowns']}")
    print(f"  risk score top {k['score_flagged']} cars -> catches {k['score_caught']} of {k['breakdowns']}")
    print(f"  rule misses {k['missed_by_rule']} breakdowns; the score's top list holds "
          f"{k['missed_but_in_score_top']} of them")
    print(f"  breakdown rate: top quarter by score {k['top_quarter_rate']:.0%}, "
          f"bottom quarter {k['bottom_quarter_rate']:.0%}  (score AUC {k['score_auc']:.2f})")
    print("  Caution: the score is tested on the same 120 cars used to design it.")


if __name__ == "__main__":
    main()
