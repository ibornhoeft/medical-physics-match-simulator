"""
run_publication_experiments.py

Runs baseline multi-year validation and four counterfactual market-dynamics
experiments in memory (never modifying programs.json on disk), exporting
publication-ready CSV summaries to data/outputs/publication/.

Usage:
    python scripts/run_publication_experiments.py --trials 200 --exp all
"""

import argparse
from contextlib import redirect_stdout
from copy import deepcopy
import io
from pathlib import Path
import random
import sys
import time
import json

import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.analysis.calibration_metrics import compute_calibration_metrics
from src.data.program_loader import load_programs
from src.models.config import SimulationConfig
from src.models.program import Program
from src.simulation.interview import conduct_interviews
from src.simulation.matching import run_matching
from src.simulation.power import keep_awake
from src.simulation.simulation import (
    create_applicants,
    remove_unranked_programs,
    submit_applications,
)

OUTPUT_DIR = Path("data/outputs/publication")

# Verified 2022-2026 NMS summary benchmarks
NMS_TARGETS = {
    2022: {"acceptable": 180, "fill_rate": 0.9301, "ranked_per_pos": 9.70, "unique_per_pos": 1.2587, "match_rate_acc": 0.7389},
    2023: {"acceptable": 224, "fill_rate": 0.9419, "ranked_per_pos": 10.70, "unique_per_pos": 1.4452, "match_rate_acc": 0.6518},
    2024: {"acceptable": 231, "fill_rate": 0.9341, "ranked_per_pos": 10.40, "unique_per_pos": 1.3832, "match_rate_acc": 0.6753},
    2025: {"acceptable": 254, "fill_rate": 0.9448, "ranked_per_pos": 10.70, "unique_per_pos": 1.4033, "match_rate_acc": 0.6732},
    2026: {"acceptable": 315, "fill_rate": 0.9799, "ranked_per_pos": 11.20, "unique_per_pos": 1.5829, "match_rate_acc": 0.6190},
}

def load_historical_applicant_counts() -> dict[int, int]:
    with open("data/match_statistics/match_statistics.json", "r", encoding="utf-8") as f:
        raw = json.load(f)
    counts = {int(yr): int(vals["participating_applicants"]) for yr, vals in raw.items()}
    counts[2026] = 403  # Active applicants submitting applications (343 submitted ROLs)
    counts[2027] = 441  # Forward projection pool
    return counts

HISTORICAL_APPLICANT_COUNTS = load_historical_applicant_counts()


def run_custom_trial(
    cfg: SimulationConfig,
    program_modifier=None,
    application_cap: int | None = None,
) -> dict:
    programs = load_programs(year=cfg.year, config=cfg)

    if program_modifier is not None:
        program_modifier(programs)

    if cfg.use_desirability_noise:
        for program in programs.values():
            std = getattr(program, "desirability_std", cfg.default_desirability_std)
            program.desirability = max(0.01, min(1.0, program.desirability + random.gauss(0, std)))

    trial_cfg = deepcopy(cfg)
    trial_cfg.num_applicants = cfg.num_applicants + 1
    applicants = create_applicants(trial_cfg)
    applicants.pop(0, None)

    if application_cap is None:
        submit_applications(applicants, programs, trial_cfg)
    else:
        for applicant in applicants.values():
            eligible = [
                p for p in programs.values()
                if applicant.has_phd or not getattr(p, "phd_required", False)
            ]
            scored = [
                (p.id, p.desirability + random.gauss(0.0, applicant.preference_noise_std))
                for p in eligible
            ]
            scored.sort(key=lambda x: x[1], reverse=True)
            applicant.program_affinity = dict(scored)
            ranking = [pid for pid, _ in scored]
            max_eligible = min(max(1, len(ranking)), int(application_cap))
            mean_val = float(trial_cfg.avg_applications_per_applicant)
            dispersion = float(trial_cfg.application_dispersion)
            p = dispersion / (dispersion + mean_val)
            raw_draw = int(np.random.negative_binomial(dispersion, p))
            n_apply = max(1, min(max_eligible, raw_draw))
            chosen = ranking[:n_apply]
            applicant.applied_programs = chosen.copy()
            applicant.ranked_programs = chosen.copy()
            for pid in chosen:
                programs[pid].applicants.append(applicant.id)

    conduct_interviews(applicants, programs, trial_cfg)
    remove_unranked_programs(applicants, programs, config=trial_cfg, personalized=False)

    pre_match_rols = {aid: list(app.ranked_programs) for aid, app in applicants.items()}
    run_matching(applicants, programs)

    sink = io.StringIO()
    with redirect_stdout(sink):
        cal = compute_calibration_metrics(
            applicants,
            programs,
            year=min(cfg.year, 2026),
            exclude_applicant_zero=False,
        )

    pool = list(applicants.values())
    phd_pool = [a for a in pool if a.has_phd]
    ms_pool = [a for a in pool if not a.has_phd]

    phd_match_rate = sum(1 for a in phd_pool if a.matched_program is not None) / max(1, len(phd_pool))
    ms_match_rate = sum(1 for a in ms_pool if a.matched_program is not None) / max(1, len(ms_pool))

    matched_ranks = []
    for a in pool:
        if a.matched_program is not None and a.matched_program in pre_match_rols[a.id]:
            matched_ranks.append(pre_match_rols[a.id].index(a.matched_program) + 1)

    top1_rate = sum(1 for r in matched_ranks if r == 1) / max(1, len(matched_ranks))
    top3_rate = sum(1 for r in matched_ranks if r <= 3) / max(1, len(matched_ranks))
    mean_matched_rank = float(np.mean(matched_ranks)) if matched_ranks else np.nan

    return {
        "positions_total": cal["positions_total"],
        "positions_filled": cal["positions_filled"],
        "fill_rate": cal["position_fill_rate"],
        "acceptable_applicants": cal["acceptable_applicants"],
        "match_rate_all": cal["match_rate"],
        "match_rate_acceptable": cal["match_rate_acceptable"],
        "ranked_per_pos": cal["applicants_ranked_per_position"],
        "unique_acceptable_per_pos": cal["unique_acceptable_applicants_per_position"],
        "apps_avg": cal["applications_avg"],
        "interviews_avg": cal["interviews_avg"],
        "phd_match_rate": phd_match_rate,
        "ms_match_rate": ms_match_rate,
        "top1_choice_share": top1_rate,
        "top3_choice_share": top3_rate,
        "mean_matched_rank": mean_matched_rank,
    }


def aggregate_trials(records: list[dict], meta: dict) -> dict:
    df = pd.DataFrame(records)
    out = dict(meta)
    for col in df.columns:
        vals = df[col].dropna()
        out[f"{col}_mean"] = round(float(vals.mean()), 4) if len(vals) > 0 else np.nan
        out[f"{col}_sd"] = round(float(vals.std()), 4) if len(vals) > 1 else 0.0
    return out


def exp_validation(trials: int) -> pd.DataFrame:
    print("\n--- Running Baseline Multi-Year Validation (2022-2027) ---")
    rows = []
    for year, n_app in HISTORICAL_APPLICANT_COUNTS.items():
        cfg = SimulationConfig(year=year, num_applicants=n_app)
        recs = [run_custom_trial(cfg) for _ in range(trials)]
        summary = aggregate_trials(recs, {"year": year, "num_applicants": n_app, "trials": trials})
        if year in NMS_TARGETS:
            for k, v in NMS_TARGETS[year].items():
                summary[f"target_{k}"] = v
        rows.append(summary)
        print(
            f"Year {year}: Fill={summary['fill_rate_mean']:.3f} | "
            f"Acc={summary['acceptable_applicants_mean']:.1f} | "
            f"Match(All)={summary['match_rate_all_mean']:.3f}"
        )
    df = pd.DataFrame(rows)
    df.to_csv(OUTPUT_DIR / "baseline_validation_2022_2027.csv", index=False)
    return df


def exp1_interview_cap(trials: int) -> pd.DataFrame:
    print("\n--- Running Experiment 1: Interview Cap (C_max) Phase Transition ---")
    caps = [5, 8, 10, 12, 14, 16, 18, 20, 25, 30, 999]
    rows = []
    for year in (2026, 2027):
        for cap in caps:
            cfg = SimulationConfig(
                year=year,
                num_applicants=HISTORICAL_APPLICANT_COUNTS[year],
                max_interviews_per_applicant=cap,
            )
            recs = [run_custom_trial(cfg) for _ in range(trials)]
            summary = aggregate_trials(recs, {"year": year, "C_max": cap, "trials": trials})
            rows.append(summary)
            print(
                f"Year {year} | C_max={cap:3d} -> Fill={summary['fill_rate_mean']:.3f} | "
                f"Unique/Pos={summary['unique_acceptable_per_pos_mean']:.3f} | "
                f"MS_Match={summary['ms_match_rate_mean']:.3f}"
            )
    df = pd.DataFrame(rows)
    df.to_csv(OUTPUT_DIR / "exp1_interview_cap_sweep.csv", index=False)
    return df


def exp2_supply_expansion(trials: int) -> pd.DataFrame:
    print("\n--- Running Experiment 2: Supply Expansion Elasticity (2027) ---")
    added_slots_list = (0, 10, 20, 30, 40, 50)
    rows = []

    for mode in ("expand_existing_top", "add_new_programs"):
        for k_slots in added_slots_list:
            cfg = SimulationConfig(year=2027, num_applicants=441)

            def modifier(programs: dict[int, Program], m: str = mode, k: int = k_slots) -> None:
                if k == 0:
                    return
                if m == "expand_existing_top":
                    therapy_progs = sorted(
                        [p for p in programs.values() if getattr(p, "track", "") == "Therapy"],
                        key=lambda p: p.desirability,
                        reverse=True,
                    )
                    for i in range(k):
                        therapy_progs[i % len(therapy_progs)].positions += 1
                elif m == "add_new_programs":
                    next_id = max(programs.keys()) + 1
                    for i in range(k):
                        p = Program(id=next_id + i, desirability=0.45, positions=1)
                        p.name = f"Synthetic New Residency {i + 1}"
                        p.track = "Therapy"
                        p.match_program = True
                        p.phd_required = False
                        p.desirability_std = cfg.default_desirability_std
                        programs[p.id] = p

            recs = [run_custom_trial(cfg, program_modifier=modifier) for _ in range(trials)]
            summary = aggregate_trials(
                recs,
                {"expansion_mode": mode, "added_slots": k_slots, "trials": trials},
            )
            rows.append(summary)
            print(
                f"Mode={mode:19s} | +{k_slots:2d} slots -> "
                f"TotalPos={summary['positions_total_mean']:.0f} | "
                f"Fill={summary['fill_rate_mean']:.3f} | "
                f"Match(All)={summary['match_rate_all_mean']:.3f}"
            )

    df = pd.DataFrame(rows)
    df.to_csv(OUTPUT_DIR / "exp2_supply_expansion.csv", index=False)
    return df


def exp3_holistic_weights(trials: int) -> pd.DataFrame:
    print("\n--- Running Experiment 3: Holistic Review Weight Orthogonalization (2027) ---")
    regimes = {
        "homogeneous_research": (0.80, 0.80, 0.80, 0.80, 0.80),
        "homogeneous_balanced": (0.50, 0.50, 0.50, 0.50, 0.50),
        "narrow_spread": (0.75, 0.65, 0.55, 0.45, 0.35),
        "calibrated_baseline": (0.95, 0.80, 0.60, 0.35, 0.05),
        "broad_holistic": (0.95, 0.75, 0.50, 0.25, 0.05),
    }
    rows = []
    for name, weights in regimes.items():
        w_ultra, w_phd, w_bal, w_clin_acad, w_clin = weights
        cfg = SimulationConfig(
            year=2027,
            num_applicants=441,
            ultra_research_weight=w_ultra,
            research_phd_weight=w_phd,
            balanced_academic_weight=w_bal,
            clinical_academic_weight=w_clin_acad,
            pure_clinical_weight=w_clin,
        )
        recs = [run_custom_trial(cfg) for _ in range(trials)]
        summary = aggregate_trials(recs, {"weight_regime": name, "trials": trials})
        rows.append(summary)
        print(
            f"Regime={name:20s} -> Filled={summary['positions_filled_mean']:.1f} | "
            f"PhD_Match={summary['phd_match_rate_mean']:.3f} | "
            f"MS_Match={summary['ms_match_rate_mean']:.3f}"
        )

    df = pd.DataFrame(rows)
    df.to_csv(OUTPUT_DIR / "exp3_holistic_weights.csv", index=False)
    return df


def exp4_application_caps(trials: int) -> pd.DataFrame:
    print("\n--- Running Experiment 4: Hard Application Caps & ROL Stability (2027) ---")
    app_caps = (10, 15, 20, 25, 30, 40, 999)
    rows = []
    for k_cap in app_caps:
        cfg = SimulationConfig(year=2027, num_applicants=441)
        cap_arg = None if k_cap == 999 else k_cap
        recs = [run_custom_trial(cfg, application_cap=cap_arg) for _ in range(trials)]
        summary = aggregate_trials(recs, {"app_cap": k_cap, "trials": trials})
        rows.append(summary)
        print(
            f"AppCap={k_cap:3d} -> AvgApps={summary['apps_avg_mean']:.1f} | "
            f"Fill={summary['fill_rate_mean']:.3f} | "
            f"Match(All)={summary['match_rate_all_mean']:.3f} | "
            f"Top1={summary['top1_choice_share_mean']:.3f}"
        )

    df = pd.DataFrame(rows)
    df.to_csv(OUTPUT_DIR / "exp4_application_caps.csv", index=False)
    return df


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--trials", type=int, default=200, help="Monte Carlo trials per point")
    parser.add_argument(
        "--exp",
        type=str,
        default="all",
        choices=("all", "validation", "1", "2", "3", "4"),
        help="Which experiment to run",
    )
    args = parser.parse_args()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()

    with keep_awake():
        if args.exp in ("all", "validation"):
            exp_validation(args.trials)
        if args.exp in ("all", "1"):
            exp1_interview_cap(args.trials)
        if args.exp in ("all", "2"):
            exp2_supply_expansion(args.trials)
        if args.exp in ("all", "3"):
            exp3_holistic_weights(args.trials)
        if args.exp in ("all", "4"):
            exp4_application_caps(args.trials)

    print(f"\nCompleted in {time.perf_counter() - t0:.1f}s. CSVs saved to {OUTPUT_DIR}/")


if __name__ == "__main__":
    main()