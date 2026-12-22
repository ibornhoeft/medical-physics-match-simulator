"""
run_refined_sweeps.py

Executes (1) an integer-by-integer C_max phase-transition sweep (4..22) and
(2) an application-cap starvation & coordinator-burden sweep for 2027,
generating summary CSVs and Figure 5 in data/outputs/publication/.
"""

from contextlib import redirect_stdout
from copy import deepcopy
import io
from pathlib import Path
import random
import sys
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.run_publication_experiments import OUTPUT_DIR, aggregate_trials, run_custom_trial
from src.data.program_loader import load_programs
from src.models.config import SimulationConfig
from src.simulation.interview import conduct_interviews
from src.simulation.matching import run_matching
from src.simulation.power import keep_awake
from src.simulation.simulation import (
    create_applicants,
    remove_unranked_programs,
)


def run_starvation_trial(cfg: SimulationConfig, app_cap: int | None) -> dict:
    programs = load_programs(year=cfg.year, config=cfg)
    if cfg.use_desirability_noise:
        for p in programs.values():
            std = getattr(p, "desirability_std", cfg.default_desirability_std)
            p.desirability = max(0.01, min(1.0, p.desirability + random.gauss(0, std)))

    # Identify bottom-quartile desirability programs before matching
    sorted_progs = sorted(programs.values(), key=lambda p: p.desirability)
    cutoff_idx = max(1, len(sorted_progs) // 4)
    bottom25_ids = {p.id for p in sorted_progs[:cutoff_idx]}

    trial_cfg = deepcopy(cfg)
    trial_cfg.num_applicants = cfg.num_applicants + 1
    applicants = create_applicants(trial_cfg)
    applicants.pop(0, None)

    for app in applicants.values():
        eligible = [
            p for p in programs.values()
            if app.has_phd or not getattr(p, "phd_required", False)
        ]
        scored = [
            (p.id, p.desirability + random.gauss(0.0, app.preference_noise_std))
            for p in eligible
        ]
        scored.sort(key=lambda x: x[1], reverse=True)
        app.program_affinity = dict(scored)
        ranking = [pid for pid, _ in scored]
        max_el = len(ranking) if app_cap is None else min(len(ranking), int(app_cap))
        max_el = max(1, max_el)
        mean_v, disp = float(trial_cfg.avg_applications_per_applicant), float(trial_cfg.application_dispersion)
        raw = int(np.random.negative_binomial(disp, disp / (disp + mean_v)))
        chosen = ranking[: max(1, min(max_el, raw))]
        app.applied_programs = chosen.copy()
        app.ranked_programs = chosen.copy()
        for pid in chosen:
            programs[pid].applicants.append(app.id)

    conduct_interviews(applicants, programs, trial_cfg)
    remove_unranked_programs(applicants, programs, config=trial_cfg, personalized=False)
    run_matching(applicants, programs)

    total_apps = sum(len(a.applied_programs) for a in applicants.values())
    ranked_apps = sum(len(a.ranked_programs) for a in applicants.values())
    waste_frac = 1.0 - (ranked_apps / max(1, total_apps))

    b25_pos = sum(programs[pid].positions for pid in bottom25_ids)
    b25_filled = sum(len(programs[pid].matched_applicants) for pid in bottom25_ids)
    all_pos = sum(p.positions for p in programs.values())
    all_filled = sum(len(p.matched_applicants) for p in programs.values())

    return {
        "apps_per_applicant": total_apps / len(applicants),
        "unranked_app_waste": waste_frac,
        "overall_fill_rate": all_filled / max(1, all_pos),
        "bottom25_fill_rate": b25_filled / max(1, b25_pos),
    }


def main(trials: int = 200) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with keep_awake():
        # 1. Integer C_max sweep (4..22 + 999)
        caps = list(range(4, 23)) + list((999,))
        c_rows = []
        for yr, n_app in ((2026, 403), (2027, 441)):
            for c in caps:
                cfg = SimulationConfig(year=yr, num_applicants=n_app, max_interviews_per_applicant=c)
                recs = [run_custom_trial(cfg) for _ in range(trials)]
                c_rows.append(aggregate_trials(recs, {"year": yr, "C_max": c}))
                print(f"[C-Sweep] yr={yr} C={c:3d} fill={c_rows[-1]['fill_rate_mean']:.4f}")
        c_df = pd.DataFrame(c_rows)
        c_df.to_csv(OUTPUT_DIR / "refined_cmax_integer_sweep.csv", index=False)

        # 2. Application-cap starvation sweep (2027)
        k_caps = (8, 10, 12, 15, 18, 20, 25, 30, 40, 999)
        k_rows = []
        for k in k_caps:
            cfg = SimulationConfig(year=2027, num_applicants=441)
            recs = [run_starvation_trial(cfg, None if k == 999 else k) for _ in range(trials)]
            k_rows.append(aggregate_trials(recs, {"app_cap": k}))
            print(f"[Starve] k={k:3d} b25_fill={k_rows[-1]['bottom25_fill_rate_mean']:.4f} waste={k_rows[-1]['unranked_app_waste_mean']:.4f}")
        k_df = pd.DataFrame(k_rows)
        k_df.to_csv(OUTPUT_DIR / "refined_appcap_starvation.csv", index=False)

    # Plot Figure 5 (2-panel)
    fig, axes = plt.subplots(1, 2, figsize=(11.0, 4.3))
    for yr, col, mk in ((2026, "#1B365D", "o"), (2027, "#D95F02", "s")):
        sub = c_df[c_df["year"] == yr].reset_index(drop=True)
        x = np.arange(len(sub))
        axes[0].errorbar(x, sub["fill_rate_mean"] * 100, yerr=sub["fill_rate_sd"] * 100, fmt=f"{mk}-", color=col, capsize=2, label=f"{yr}")
    axes[0].set_xticks(np.arange(len(caps)))
    axes[0].set_xticklabels(tuple("∞" if c == 999 else str(c) for c in caps), rotation=45)
    axes[0].set_xlabel("Interview Cap ($C_{\\max}$)")
    axes[0].set_ylabel("Position Fill Rate (%)")
    axes[0].set_title("A. Fine-Grained Fill Rate Phase Transition")
    axes[0].legend(frameon=False)

    xk = np.arange(len(k_df))
    axes[1].errorbar(xk, k_df["overall_fill_rate_mean"] * 100, yerr=k_df["overall_fill_rate_sd"] * 100, fmt="o-", color="#1B365D", capsize=2.5, label="Overall Fill Rate (%)")
    axes[1].errorbar(xk, k_df["bottom25_fill_rate_mean"] * 100, yerr=k_df["bottom25_fill_rate_sd"] * 100, fmt="s--", color="#D95F02", capsize=2.5, label="Bottom-25% Desirability Fill (%)")
    axes[1].plot(xk, k_df["unranked_app_waste_mean"] * 100, "^:", color="#008080", label="Unranked App Waste (%)")
    axes[1].set_xticks(xk)
    axes[1].set_xticklabels(tuple("∞" if k == 999 else str(k) for k in k_caps), rotation=45)
    axes[1].set_xlabel("Application Cap ($k_{\\max}$)")
    axes[1].set_ylabel("Percentage (%)")
    axes[1].set_title("B. Low-Desirability Starvation vs. Review Waste")
    axes[1].legend(frameon=False, fontsize=8)

    fig.tight_layout()
    (OUTPUT_DIR / "figures").mkdir(parents=True, exist_ok=True)
    fig.savefig(OUTPUT_DIR / "figures" / "fig5_refined_phase_and_starvation.pdf", dpi=300, bbox_inches="tight")
    fig.savefig(OUTPUT_DIR / "figures" / "fig5_refined_phase_and_starvation.png", dpi=300, bbox_inches="tight")
    print("Saved Fig 5!")


if __name__ == "__main__":
    main(trials=200)