"""
run_2020_2027_update.py

Reads 2020-2026 NMS benchmarks directly from data/match_statistics/match_statistics.json,
extends baseline validation and the C_max sweep across 2020-2027, and exports
updated Figures 1, 2, and 4 matching the exact LaTeX manuscript labels.
"""

import json
from pathlib import Path
import sys
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.plot_publication_figures import PALETTE, save_fig
from scripts.run_publication_experiments import OUTPUT_DIR, aggregate_trials, run_custom_trial
from src.models.config import SimulationConfig
from src.simulation.power import keep_awake

STATS_JSON = Path("data/match_statistics/match_statistics.json")


def load_nms_benchmarks() -> tuple[dict[int, int], dict[int, dict]]:
    with open(STATS_JSON, "r", encoding="utf-8") as f:
        raw = json.load(f)

    counts: dict[int, int] = {}
    targets: dict[int, dict] = {}
    for yr_str, d in raw.items():
        yr = int(yr_str)
        # Use active_applicants if recorded (e.g., 403 in 2026), else participating_applicants
        counts[yr] = int(d.get("active_applicants", d["participating_applicants"]))
        pos_off = float(d["positions_offered"])
        pos_fill = float(d["positions_filled"])
        acc = float(d["acceptable_applicants"])
        targets[yr] = {
            "acceptable": acc,
            "fill_rate": round(pos_fill / pos_off, 4),
            "ranked_per_pos": float(d["ranked_per_position"]),
            "unique_per_pos": round(acc / pos_off, 4),
            "match_rate_acc": round(pos_fill / acc, 4),
        }
    counts[2027] = 441
    return counts, targets


def main(trials: int = 500) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    counts, targets = load_nms_benchmarks()
    all_years = sorted(counts.keys())  # 2020..2027

    with keep_awake():
        # 1. Baseline Validation (2020-2027)
        val_rows = []
        for yr in all_years:
            cfg = SimulationConfig(year=yr, num_applicants=counts[yr])
            recs = [run_custom_trial(cfg) for _ in range(trials)]
            row = aggregate_trials(recs, {"year": yr, "num_applicants": counts[yr], "trials": trials})
            if yr in targets:
                for k, v in targets[yr].items():
                    row[f"target_{k}"] = v
            val_rows.append(row)
            print(f"[Val] {yr}: Fill={row['fill_rate_mean']:.3f} | Acc={row['acceptable_applicants_mean']:.1f}")
        val_df = pd.DataFrame(val_rows)
        val_df.to_csv(OUTPUT_DIR / "baseline_validation_2020_2027.csv", index=False)

        # 2. C_max Sweep Across All Cycles (2020-2027)
        caps = (4, 6, 8, 9, 10, 12, 14, 16, 18, 20, 22, 999)
        c_rows = []
        for yr in all_years:
            for c in caps:
                cfg = SimulationConfig(year=yr, num_applicants=counts[yr], max_interviews_per_applicant=c)
                recs = [run_custom_trial(cfg) for _ in range(trials)]
                c_rows.append(aggregate_trials(recs, {"year": yr, "C_max": c}))
            print(f"[C-Sweep] Completed cycle {yr}")
        c_df = pd.DataFrame(c_rows)
        c_df.to_csv(OUTPUT_DIR / "cmax_sweep_2020_2027.csv", index=False)

    # --- Regenerate Figure 1 (2020-2027 Validation) ---
    hist = val_df[val_df["year"] <= 2026].copy()
    proj = val_df[val_df["year"] == 2027].iloc[0]
    fig, axes = plt.subplots(2, 2, figsize=(10.5, 7.5))
    yrs_h = hist["year"].astype(int)
    xticks_all = list(range(2020, 2028))

    panels = (
        (0, 0, "acceptable_applicants", "target_acceptable", 1.0, "A. Acceptable Applicants", "Number of Applicants", None),
        (0, 1, "unique_acceptable_per_pos", "target_unique_per_pos", 1.0, "B. Market Concentration (Acceptable / Slot)", "Unique Acceptable / Position", None),
        (1, 0, "fill_rate", "target_fill_rate", 100.0, "C. Position Fill Rate", "Positions Filled (%)", (88, 102)),
        (1, 1, "match_rate_acceptable", "target_match_rate_acc", 100.0, "D. Match Rate (Acceptable Applicants)", "Matched (%)", (50, 85)),
    )
    for r, c_idx, sim_col, tgt_col, scale, title, ylabel, ylim in panels:
        ax = axes[r, c_idx]
        ax.errorbar(yrs_h, hist[f"{sim_col}_mean"] * scale, yerr=hist[f"{sim_col}_sd"] * scale,
                    fmt="o-", color=PALETTE["navy"], capsize=3, label="Simulated (Mean ± SD)")
        ax.plot(yrs_h, hist[tgt_col] * scale, "s--", color=PALETTE["coral"], label="Actual NMS")
        ax.errorbar(tuple((2027,)), tuple((proj[f"{sim_col}_mean"] * scale,)), yerr=tuple((proj[f"{sim_col}_sd"] * scale,)),
                    fmt="D", color=PALETTE["teal"], capsize=3, label="2027 Forecast (N=441)")
        ax.set_title(title)
        ax.set_ylabel(ylabel)
        if ylim:
            ax.set_ylim(*ylim)
        ax.set_xticks(xticks_all)
        if r == 0 and c_idx == 0:
            ax.legend(loc="upper left", frameon=False)
    fig.tight_layout(pad=1.8)
    save_fig(fig, "fig1_historical_validation")

    # --- Regenerate Figure 2 (2020-2027 C_max Phase Transition) ---
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.3))
    cmap = plt.cm.viridis(np.linspace(0.1, 0.92, len(all_years)))
    x_pos = np.arange(len(caps))
    labels = tuple("∞" if c == 999 else str(c) for c in caps)

    for idx, yr in enumerate(all_years):
        sub = c_df[c_df["year"] == yr].reset_index(drop=True)
        lw = 2.2 if yr in (2026, 2027) else 1.2
        alpha = 1.0 if yr in (2026, 2027) else 0.65
        axes[0].plot(x_pos, sub["fill_rate_mean"] * 100, "o-", color=cmap[idx], lw=lw, alpha=alpha, markersize=4, label=str(yr))
        axes[1].plot(x_pos, sub["unique_acceptable_per_pos_mean"], "o-", color=cmap[idx], lw=lw, alpha=alpha, markersize=4)
        axes[2].plot(x_pos, sub["top1_choice_share_mean"] * 100, "o-", color=cmap[idx], lw=lw, alpha=alpha, markersize=4)

    axes[0].axvline(9, color=PALETTE["slate"], linestyle=":", alpha=0.8)
    axes[0].set_title("A. Fill Rate Phase Transition (2020–2027)")
    axes[0].set_ylabel("Positions Filled (%)")
    axes[0].set_ylim(90, 100.8)
    axes[0].legend(ncol=2, frameon=False, fontsize=7.5, loc="lower right")

    axes[1].axvline(9, color=PALETTE["slate"], linestyle=":", alpha=0.8)
    axes[1].set_title("B. Candidate Pool Redistribution")
    axes[1].set_ylabel("Unique Acceptable / Position")

    axes[2].axvline(9, color=PALETTE["slate"], linestyle=":", alpha=0.8)
    axes[2].set_title("C. Applicant Top-Choice Match Share")
    axes[2].set_ylabel("Matched to #1 Choice (%)")

    for ax in axes:
        ax.set_xticks(x_pos)
        ax.set_xticklabels(labels, rotation=45, ha="right")
        ax.set_xlabel("Per-Applicant Interview Cap ($C_{\\max}$)")
    fig.tight_layout(pad=1.5)
    save_fig(fig, "fig2_interview_cap_phase_transition")

    # --- Regenerate Figure 4 (Combined Starvation & Review Waste from refined CSV) ---
    starve_path = OUTPUT_DIR / "refined_appcap_starvation.csv"
    if starve_path.exists():
        k_df = pd.read_csv(starve_path)
        xk = np.arange(len(k_df))
        k_labels = tuple("∞" if int(k) == 999 else str(int(k)) for k in k_df["app_cap"])
        fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.3))

        ax1 = axes[0]
        ax1_t = ax1.twinx()
        ax1_t.spines["top"].set_visible(False)
        l1 = ax1.errorbar(xk, k_df["apps_per_applicant_mean"], yerr=k_df["apps_per_applicant_sd"], fmt="o-", color=PALETTE["coral"], capsize=3, label="Mean Apps / Applicant")
        l2 = ax1_t.errorbar(xk, k_df["unranked_app_waste_mean"] * 100, yerr=k_df["unranked_app_waste_sd"] * 100, fmt="s--", color=PALETTE["navy"], capsize=3, label="Unranked App Waste (%)")
        ax1.set_title("A. Application Load & Unranked Waste")
        ax1.set_xlabel("Hard Application Cap ($k_{\\max}$)")
        ax1.set_ylabel("Mean Applications Submitted", color=PALETTE["coral"])
        ax1_t.set_ylabel("Unranked Application Waste (%)", color=PALETTE["navy"])
        ax1.set_xticks(xk)
        ax1.set_xticklabels(k_labels, rotation=40)
        ax1.legend((l1, l2), (l1.get_label(), l2.get_label()), frameon=False, loc="center right")

        axes[1].errorbar(xk, k_df["overall_fill_rate_mean"] * 100, yerr=k_df["overall_fill_rate_sd"] * 100, fmt="o-", color=PALETTE["teal"], capsize=3, label="Overall Fill Rate (%)")
        axes[1].errorbar(xk, k_df["bottom25_fill_rate_mean"] * 100, yerr=k_df["bottom25_fill_rate_sd"] * 100, fmt="s--", color=PALETTE["purple"], capsize=3, label="Bottom-25% Desirability Fill (%)")
        axes[1].set_title("B. Overall vs. Low-Desirability Fill Rate")
        axes[1].set_xlabel("Hard Application Cap ($k_{\\max}$)")
        axes[1].set_ylabel("Positions Filled (%)")
        axes[1].set_xticks(xk)
        axes[1].set_xticklabels(k_labels, rotation=40)
        axes[1].legend(frameon=False, loc="lower right")

        fig.tight_layout(pad=1.6)
        save_fig(fig, "fig4_application_caps")


if __name__ == "__main__":
    main(trials=200)