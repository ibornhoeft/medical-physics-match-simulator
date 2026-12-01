"""
calibrate_interview_cap.py

Sweeps `max_interviews_per_applicant` across historical NMS Match cycles
(2022-2026) and compares simulated market concentration metrics—especially
Unique Acceptable Applicants per Position—against verified NMS targets.

Usage:
    python scripts/calibrate_interview_cap.py --trials 100
"""

import argparse
from collections import defaultdict
from contextlib import redirect_stdout
from copy import deepcopy
import io
from pathlib import Path
import sys
import time

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.models.config import SimulationConfig
from src.simulation.power import keep_awake
from src.simulation.simulation import run_single_simulation

OUTPUT_DIR = Path("data/outputs")

# Verified NMS MedPhys Match summary statistics (2022-2026)
NMS_HISTORICAL_TARGETS = {
    2022: {
        "unique_acceptable_per_pos": 1.26,
        "ranked_per_pos": 10.6,
        "fill_rate": 0.944,
        "acceptable_match_rate": 0.739,
    },
    2023: {
        "unique_acceptable_per_pos": 1.45,
        "ranked_per_pos": 11.4,
        "fill_rate": 0.964,
        "acceptable_match_rate": 0.665,
    },
    2024: {
        "unique_acceptable_per_pos": 1.38,
        "ranked_per_pos": 10.9,
        "fill_rate": 0.984,
        "acceptable_match_rate": 0.713,
    },
    2025: {
        "unique_acceptable_per_pos": 1.40,
        "ranked_per_pos": 10.7,
        "fill_rate": 0.950,
        "acceptable_match_rate": 0.679,
    },
    2026: {
        "unique_acceptable_per_pos": 1.58,
        "ranked_per_pos": 11.2,
        "fill_rate": 0.976,
        "acceptable_match_rate": 0.569,
    },
}


def run_cap_sweep(
    years: list[int],
    caps: list[int],
    trials: int,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    base_cfg = SimulationConfig()
    detailed_rows: list[dict] = []

    total_points = len(years) * len(caps)
    completed = 0
    t0 = time.perf_counter()
    sink = io.StringIO()

    with keep_awake():
        for cap in caps:
            for year in years:
                cfg = deepcopy(base_cfg)
                cfg.year = year
                cfg.trials = trials
                cfg.max_interviews_per_applicant = cap

                metric_sums: dict[str, float] = defaultdict(float)
                metric_counts: dict[str, int] = defaultdict(int)

                with redirect_stdout(sink):
                    for _ in range(trials):
                        res = run_single_simulation(
                            cfg,
                            preferences=None,
                            personalized=False,
                            run_validation=True,
                        )
                        cal = res.get("calibration_metrics") or {}
                        for k, v in cal.items():
                            if isinstance(v, (int, float)) and not isinstance(v, bool):
                                metric_sums[k] += float(v)
                                metric_counts[k] += 1

                avg = {
                    k: metric_sums[k] / metric_counts[k]
                    for k in metric_sums
                    if metric_counts[k] > 0
                }

                tgt = NMS_HISTORICAL_TARGETS.get(year, {})
                sim_unique = avg.get("unique_acceptable_applicants_per_position")
                tgt_unique = tgt.get("unique_acceptable_per_pos")

                sim_ranked = avg.get("applicants_ranked_per_position")
                tgt_ranked = tgt.get("ranked_per_pos")

                sim_fill = avg.get("position_fill_rate")
                tgt_fill = tgt.get("fill_rate")

                sim_match = avg.get("match_rate_acceptable")
                tgt_match = tgt.get("acceptable_match_rate")

                row = {
                    "max_interviews": cap,
                    "year": year,
                    "trials": trials,
                    "sim_unique_acceptable_per_pos": round(sim_unique, 4),
                    "target_unique_acceptable_per_pos": tgt_unique,
                    "err_unique_per_pos": round(abs(sim_unique - tgt_unique), 4),
                    "sim_ranked_per_pos": round(sim_ranked, 4),
                    "target_ranked_per_pos": tgt_ranked,
                    "err_ranked_per_pos": round(abs(sim_ranked - tgt_ranked), 4),
                    "sim_fill_rate": round(sim_fill, 4),
                    "target_fill_rate": tgt_fill,
                    "err_fill_rate": round(abs(sim_fill - tgt_fill), 4),
                    "sim_acceptable_match_rate": round(sim_match, 4),
                    "target_acceptable_match_rate": tgt_match,
                    "err_acceptable_match_rate": round(abs(sim_match - tgt_match), 4),
                }
                detailed_rows.append(row)

                completed += 1
                print(
                    f"[{completed}/{total_points}] cap={cap} | year={year} | "
                    f"unique/pos={row['sim_unique_acceptable_per_pos']:.3f} "
                    f"(target={tgt_unique:.2f}) | elapsed={time.perf_counter() - t0:.1f}s"
                )

    detailed_df = pd.DataFrame(detailed_rows)

    summary_rows = []
    for cap, grp in detailed_df.groupby("max_interviews"):
        summary_rows.append(
            {
                "max_interviews": int(cap),
                "mean_sim_unique_per_pos": round(grp["sim_unique_acceptable_per_pos"].mean(), 4),
                "mae_unique_per_pos": round(grp["err_unique_per_pos"].mean(), 4),
                "mean_sim_ranked_per_pos": round(grp["sim_ranked_per_pos"].mean(), 4),
                "mae_ranked_per_pos": round(grp["err_ranked_per_pos"].mean(), 4),
                "mean_sim_fill_rate": round(grp["sim_fill_rate"].mean(), 4),
                "mae_fill_rate": round(grp["err_fill_rate"].mean(), 4),
                "mean_sim_match_rate": round(grp["sim_acceptable_match_rate"].mean(), 4),
                "mae_match_rate": round(grp["err_acceptable_match_rate"].mean(), 4),
            }
        )

    return detailed_df, pd.DataFrame(summary_rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--min-cap", type=int, default=15)
    parser.add_argument("--max-cap", type=int, default=22)
    parser.add_argument("--trials", type=int, default=100)
    parser.add_argument("--years", type=int, nargs="+", default=[2022, 2023, 2024, 2025, 2026])
    args = parser.parse_args()

    caps = list(range(args.min_cap, args.max_cap + 1))
    detailed_df, summary_df = run_cap_sweep(years=args.years, caps=caps, trials=args.trials)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    detailed_path = OUTPUT_DIR / "interview_cap_calibration_by_year.csv"
    summary_path = OUTPUT_DIR / "interview_cap_calibration_summary.csv"

    detailed_df.to_csv(detailed_path, index=False)
    summary_df.to_csv(summary_path, index=False)

    print("\n=== Summary Across Years (2022-2026) ===")
    print(summary_df.to_string(index=False))
    print(f"\nSaved to {summary_path}")


if __name__ == "__main__":
    main()