"""analyze.py - which factors predict a breakdown, and a risk ranking for every car.

Summary: compares the cars that broke down with the cars that did not, one column at a time, and reports which
columns separate the groups and which do not. Cars are then ranked by a simple risk score built from distance
since the last service and workload. The results are printed when it runs and come from the data file.
The data is small and the score is tested on the cars it was designed on: treat it as a hint, not proof.

Run:  python analyze.py            (ranks all cars)
      python analyze.py --top 20   (only the 20 riskiest)

The scoring and rule comparison come from crystal_wrench.py, which the dashboard also uses.
"""

import argparse

import crystal_wrench as cw
from km_wachter import SERVICE_INTERVAL_KM

BANDS = {
    "km_since_service": [0, 3000, 6000, 9000, 12000, 15000, float("inf")],
    "avg_daily_km": [0, 90, 120, 150, 180, float("inf")],
    "load_factor": [0, 0.4, 0.55, 0.7, float("inf")],
    "odometer_km": [0, 30000, 60000, 90000, float("inf")],
}


def rate_by_band(rows: list[dict], column: str, edges: list[float]) -> list[tuple]:
    """Breakdown rate for cars whose value of `column` falls in each band."""
    result = []
    for lo, hi in zip(edges, edges[1:]):
        group = [r for r in rows if lo <= r[column] < hi]
        broke = sum(r["broke_down"] for r in group)
        result.append((lo, hi, len(group), broke))
    return result


def band_label(lo: float, hi: float) -> str:
    """Readable label such as '12000-15000' or '15000+'."""
    return f"{lo:g}+" if hi == float("inf") else f"{lo:g}-{hi:g}"


def print_section(title: str) -> None:
    print(f"\n{title}\n{'-' * len(title)}")


def print_data_check(scored: list[dict]) -> None:
    """Say how much data there is and which rows look wrong."""
    breakdowns = sum(c["broke_down"] for c in scored)
    impossible = [c["car_id"] for c in scored if c["data_issue"]]
    over = [c for c in scored if c["km_since_service"] > SERVICE_INTERVAL_KM]
    print_section("1. The data")
    print(f"  {len(scored)} cars, {breakdowns} broke down ({breakdowns / len(scored):.0%}).")
    print(f"  Questionable rows: {len(impossible)} show more km since service than the odometer "
          f"({', '.join(sorted(impossible))}). They are kept in the ranking and marked.")
    print(f"  Only {len(over)} cars are past the {SERVICE_INTERVAL_KM:,} km interval: too few to say anything about them.")


def print_factors(rows: list[dict]) -> None:
    """Compare broke-down and healthy cars, one column at a time."""
    print_section("2. Which columns separate the cars that broke down?")
    print(f"  {'column':<17}{'broke':>10}{'healthy':>10}{'effect':>8}{'AUC':>6}  verdict")
    table = cw.factor_table(rows)
    for t in table:
        verdict = "separates the groups" if t["useful"] else "no signal (coin flip)"
        print(f"  {t['factor']:<17}{t['mean_broke']:>10.1f}{t['mean_ok']:>10.1f}"
              f"{t['effect_size']:>8.2f}{t['auc']:>6.2f}  {verdict}")
    print("  AUC = chance a random broken-down car scores higher than a random healthy one (0.50 = coin flip).")
    for column, edges in BANDS.items():
        print(f"\n  Breakdown rate by {column}:")
        for lo, hi, n, broke in rate_by_band(rows, column, edges):
            share = f"{broke / n:.0%}" if n else "-"
            print(f"    {band_label(lo, hi):>13}  cars={n:<3} broke={broke:<3} {share:>4}  {'#' * round(broke / n * 30) if n else ''}")
    separate = [t["factor"] for t in table if t["useful"]]
    no_signal = [t["factor"] for t in table if not t["useful"]]
    print(f"\n  Separate the groups (AUC away from 0.50): {', '.join(separate) or 'none'}.")
    print(f"  No clear signal (AUC near 0.50): {', '.join(no_signal) or 'none'}.")


def print_ranking(scored: list[dict], top: int) -> None:
    """Print the cars ranked by risk, highest first."""
    print_section(f"5. Risk ranking (top {top} of {len(scored)}, highest risk first)")
    print(f"  Score = distance points (0-{cw.DISTANCE_MAX}) + workload points (0-{cw.WORKLOAD_MAX}). "
          "rule = flagged by the 80% rule today.")
    print(f"  {'rank':<5}{'car':<10}{'risk':>6}{'dist':>7}{'work':>7}  {'rule':<5}{'broke down':<11}note")
    for rank, c in enumerate(scored[:top], 1):
        note = "questionable row" if c["data_issue"] else ""
        print(f"  {rank:<5}{c['car_id']:<10}{c['risk']:>6.1f}{c['distance_points']:>7.1f}{c['workload_points']:>7.1f}"
              f"  {'YES' if c['rule_flag'] else 'no':<5}{'yes' if c['broke_down'] else 'no':<11}{note}")


def print_comparison(scored: list[dict]) -> None:
    """Compare the risk score with the 80% rule, without overselling it."""
    k = cw.compare_with_rule(scored)
    w = cw.watchlist_summary(scored)
    print_section("3. Risk score next to the 80% rule")
    print(f"  Same list size ({k['rule_flagged']} cars): the 80% rule catches {k['rule_caught']} of "
          f"{k['breakdowns']} breakdowns, the risk score's top {k['score_flagged']} catches {k['score_caught']}.")
    if k["score_caught"] <= k["rule_caught"]:
        print("  So the score does not beat the rule. It is an addition, not a replacement.")
    print(f"  The rule misses {k['missed_by_rule']} breakdowns; the score ranks them {k['missed_rank_best']} to "
          f"{k['missed_rank_worst']} of {k['cars']}, so it does not find them either.")
    print(f"  What it adds, among the {w['unflagged']} cars the rule does not flag "
          f"(baseline {w['base_rate']:.0%} broke down):")
    print(f"    top {w['top_n']} by risk: {w['top_hits']} broke down ({w['top_rate']:.0%})")
    print(f"    lowest-risk {w['safe_n']}: {w['safe_hits']} broke down")
    print(f"  Overall ranking quality: AUC {k['score_auc']:.2f}; top quarter {k['top_quarter_rate']:.0%} broke down, "
          f"bottom quarter {k['bottom_quarter_rate']:.0%}.")


def print_limitations(scored: list[dict]) -> None:
    """State plainly why these numbers must not be over-trusted."""
    breakdowns = sum(c["broke_down"] for c in scored)
    print_section("4. Limitations")
    print(f"  - Small data: {len(scored)} cars and {breakdowns} breakdowns. A few cars can swing any percentage.")
    print(f"  - In-sample: the cut-offs ({cw.STEP_START_KM:,} and {cw.STEP_JUMP_KM:,} km) and the "
          f"{cw.DISTANCE_MAX}/{cw.WORKLOAD_MAX} weights were chosen after looking at")
    print("    these same cars, and the results above are measured on them. New cars will probably do worse.")
    print("  - Questionable rows: see section 1. They are scored but should be checked at the source.")
    print("  - Pattern, not proof: this shows what went with breakdowns, not what caused them.")
    print("  - Live fleet records have no km-per-day or load-factor fields, so the score cannot run on them yet.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Breakdown-risk analysis of fleet_history.csv")
    parser.add_argument("--top", type=int, default=None, help="show only the N riskiest cars (default: all)")
    args = parser.parse_args()
    rows = cw.load_history()
    scored = cw.score_all(rows)
    top = len(scored) if args.top is None else max(1, min(args.top, len(scored)))
    print("KM-Waechter breakdown-risk analysis (fleet_history.csv)")
    print_data_check(scored)
    print_factors(rows)
    print_comparison(scored)
    print_limitations(scored)
    print_ranking(scored, top)


if __name__ == "__main__":
    main()
