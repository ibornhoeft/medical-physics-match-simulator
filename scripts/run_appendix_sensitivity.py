"""
run_appendix_sensitivity.py

Executes multi-parameter sensitivity sweeps (n=500 trials/point) across
screening noise, ranking noise, interview multiplier, and applicant rank
retention for 2027 (N=441), plus regenerates Figure 2 with full y-axis bounds
and generates Appendix Figure A1.
"""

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


def replot_fig2_full_bounds() -> None:
    c_path = OUTPUT_DIR / "cmax_sweep_2020_2027.csv"
    if not c_path.exists():
        return
    c_df = pd.read_csv(c_path)
    all_years = sorted(c_df["year"].unique())
    caps = sorted(c_df["C_max"].unique())
    x_pos = np.arange(len(caps))
    labels = tuple("∞" if c == 999 else str(int(c)) for c in caps)

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.3))
    cmap = plt.cm.viridis(np.linspace(0.1, 0.92, len(all_years)))

    for idx, yr in enumerate(all_years):
        sub = c_df[c_df["year"] == yr].sort_values("C_max").reset_index(drop=True)
        lw = 2.2 if yr in (2026, 2027) else 1.2
        alpha = 1.0 if yr in (2026, 2027) else 0.65
        axes[0].plot(x_pos, sub["fill_rate_mean"] * 100, "o-", color=cmap[idx], lw=lw, alpha=alpha, markersize=4, label=str(int(yr)))
        axes[1].plot(x_pos, sub["unique_acceptable_per_pos_mean"], "o-", color=cmap[idx], lw=lw, alpha=alpha, markersize=4)
        axes[2].plot(x_pos, sub["top1_choice_share_mean"] * 100, "o-", color=cmap[idx], lw=lw, alpha=alpha, markersize=4)

    axes[0].axvline(9, color=PALETTE["slate"], linestyle=":", alpha=0.8)
    axes[0].set_title("A. Fill Rate Phase Transition (2020–2027)")
    axes[0].set_ylabel("Positions Filled (%)")
    axes[0].set_ylim(82, 100.8)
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


def main(trials: int = 500) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    replot_fig2_full_bounds()

    caps = (4, 6, 8, 10, 12, 16, 20, 999)
    sweeps = {
        "screening_noise_std": (0.05, 0.15, 0.25, 0.40, 0.60),
        "ranking_noise_std": (0.20, 0.40, 0.65, 0.90, 1.20),
        "interviews_per_position": (8.0, 10.0, 12.5, 15.0, 18.0),
        "applicant_rank_rate": (0.80, 0.88, 0.95, 1.00),
    }

    all_rows = []
    with keep_awake():
        for param_name, values in sweeps.items():
            for val in values:
                for c in caps:
                    cfg = SimulationConfig(year=2027, num_applicants=441, max_interviews_per_applicant=c)
                    setattr(cfg, param_name, val)
                    recs = [run_custom_trial(cfg) for _ in range(trials)]
                    all_rows.append(aggregate_trials(recs, {"parameter": param_name, "param_value": val, "C_max": c}))
                print(f"[Appendix] {param_name}={val} complete")

    df = pd.DataFrame(all_rows)
    df.to_csv(OUTPUT_DIR / "appendix_full_sensitivity_2027.csv", index=False)

    # Plot 2x2 Appendix Figure A1
    fig, axes = plt.subplots(2, 2, figsize=(11.0, 7.8))
    x_pos = np.arange(len(caps))
    labels = tuple("∞" if c == 999 else str(c) for c in caps)
    panel_meta = (
        (0, 0, "screening_noise_std", "A. Screening Noise ($\\sigma_{\\mathrm{scr}}$)"),
        (0, 1, "ranking_noise_std", "B. Post-Interview Noise ($\\sigma_{\\mathrm{rnk}}$)"),
        (1, 0, "interviews_per_position", "C. Interviews per Position ($\\mu_{\\mathrm{int}}$)"),
        (1, 1, "applicant_rank_rate", "D. Applicant Rank Retention ($r_{\\mathrm{app}}$)"),
    )

    for r, c_idx, p_name, title in panel_meta:
        ax = axes[r, c_idx]
        sub_p = df[df["parameter"] == p_name]
        vals = sorted(sub_p["param_value"].unique())
        colors = plt.cm.plasma(np.linspace(0.1, 0.85, len(vals)))
        for idx, v in enumerate(vals):
            sub_v = sub_p[sub_p["param_value"] == v].sort_values("C_max")
            ax.plot(x_pos, sub_v["fill_rate_mean"] * 100, "o-", color=colors[idx], markersize=4, label=f"{v:g}")
        ax.set_title(title)
        ax.set_ylabel("Position Fill Rate (%)")
        ax.set_xlabel("Interview Cap ($C_{\\max}$)")
        ax.set_xticks(x_pos)
        ax.set_xticklabels(labels, rotation=40)
        ax.legend(title="Value", frameon=False, fontsize=8, loc="lower right")

    fig.tight_layout(pad=1.6)
    save_fig(fig, "figA1_parameter_sensitivity")


if __name__ == "__main__":
    main(trials=500)