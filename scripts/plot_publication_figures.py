"""
plot_publication_figures.py

Generates four multi-panel, 300-DPI publication figures (PDF + PNG) from
the CSV outputs in data/outputs/publication/.

Usage:
    python scripts/plot_publication_figures.py
"""

from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

DATA_DIR = Path("data/outputs/publication")
FIG_DIR = DATA_DIR / "figures"

# Clean, colorblind-safe publication styling
plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
    "font.size": 10,
    "axes.titlesize": 11,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "legend.fontsize": 8.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
})

PALETTE = {
    "navy": "#1B365D",
    "teal": "#008080",
    "coral": "#D95F02",
    "purple": "#7570B3",
    "slate": "#4D4D4D",
    "gold": "#E6AB02",
}


def save_fig(fig: plt.Figure, name: str) -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / f"{name}.pdf")
    fig.savefig(FIG_DIR / f"{name}.png")
    plt.close(fig)
    print(f"Saved {FIG_DIR / name}.pdf and .png")


def plot_fig1_validation() -> None:
    df = pd.read_csv(DATA_DIR / "baseline_validation_2022_2027.csv")
    hist = df[df["year"] <= 2026].copy()
    proj = df[df["year"] == 2027].iloc[0]

    fig, axes = plt.subplots(2, 2, figsize=(10.5, 7.5))
    years = hist["year"].astype(int)

    # Panel A: Acceptable Applicants
    ax = axes[0, 0]
    ax.errorbar(years, hist["acceptable_applicants_mean"], yerr=hist["acceptable_applicants_sd"],
                fmt="o-", color=PALETTE["navy"], capsize=3, label="Simulated (Mean ± SD)")
    ax.plot(years, hist["target_acceptable"], "s--", color=PALETTE["coral"], label="Actual NMS")
    ax.errorbar([2027], [proj["acceptable_applicants_mean"]], yerr=[proj["acceptable_applicants_sd"]],
                fmt="D", color=PALETTE["teal"], capsize=3, label="2027 Projection (N=441)")
    ax.set_title("A. Acceptable Applicants")
    ax.set_ylabel("Number of Applicants")
    xticks_all = list(range(2022, 2028))
    ax.legend(loc="upper left", frameon=False)

    # Panel B: Unique Acceptable per Position
    ax = axes[0, 1]
    ax.errorbar(years, hist["unique_acceptable_per_pos_mean"], yerr=hist["unique_acceptable_per_pos_sd"],
                fmt="o-", color=PALETTE["navy"], capsize=3, label="Simulated")
    ax.plot(years, hist["target_unique_per_pos"], "s--", color=PALETTE["coral"], label="Actual NMS")
    ax.errorbar([2027], [proj["unique_acceptable_per_pos_mean"]], yerr=[proj["unique_acceptable_per_pos_sd"]],
                fmt="D", color=PALETTE["teal"], capsize=3, label="2027 Projection")
    ax.set_title("B. Market Concentration (Acceptable / Slot)")
    ax.set_ylabel("Unique Acceptable / Position")
    xticks_all = list(range(2022, 2028))


    # Panel C: Position Fill Rate (%)
    ax = axes[1, 0]
    ax.errorbar(years, hist["fill_rate_mean"] * 100, yerr=hist["fill_rate_sd"] * 100,
                fmt="o-", color=PALETTE["navy"], capsize=3, label="Simulated")
    ax.plot(years, hist["target_fill_rate"] * 100, "s--", color=PALETTE["coral"], label="Actual NMS")
    ax.errorbar([2027], [proj["fill_rate_mean"] * 100], yerr=[proj["fill_rate_sd"] * 100],
                fmt="D", color=PALETTE["teal"], capsize=3, label="2027 Projection")
    ax.set_title("C. Position Fill Rate")
    ax.set_ylabel("Positions Filled (%)")
    ax.set_ylim(88, 102)
    xticks_all = list(range(2022, 2028))

    # Panel D: Match Rate Among Acceptable Applicants (%)
    ax = axes[1, 1]
    ax.errorbar(years, hist["match_rate_acceptable_mean"] * 100, yerr=hist["match_rate_acceptable_sd"] * 100,
                fmt="o-", color=PALETTE["navy"], capsize=3, label="Simulated")
    ax.plot(years, hist["target_match_rate_acc"] * 100, "s--", color=PALETTE["coral"], label="Actual NMS")
    ax.errorbar([2027], [proj["match_rate_acceptable_mean"] * 100], yerr=[proj["match_rate_acceptable_sd"] * 100],
                fmt="D", color=PALETTE["teal"], capsize=3, label="2027 Projection")
    ax.set_title("D. Match Rate (Acceptable Applicants)")
    ax.set_ylabel("Matched (%)")
    ax.set_ylim(50, 85)
    xticks_all = list(range(2022, 2028))

    fig.tight_layout(pad=1.8)
    save_fig(fig, "fig1_historical_validation")


def plot_fig2_interview_cap() -> None:
    df = pd.read_csv(DATA_DIR / "exp1_interview_cap_sweep.csv")
    df["cap_label"] = df["C_max"].apply(lambda x: "Uncapped" if x >= 999 else str(int(x)))
    x_pos = np.arange(len(df[df["year"] == 2026]))
    labels = df[df["year"] == 2026]["cap_label"].tolist()

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.2))

    for year, color, marker in [(2026, PALETTE["navy"], "o"), (2027, PALETTE["coral"], "s")]:
        sub = df[df["year"] == year].reset_index(drop=True)

        # Panel A: Fill Rate Phase Transition
        axes[0].errorbar(x_pos, sub["fill_rate_mean"] * 100, yerr=sub["fill_rate_sd"] * 100,
                         fmt=f"{marker}-", color=color, capsize=2.5, label=f"{year} Cycle")

        # Panel B: Unique Acceptable per Position
        axes[1].errorbar(x_pos, sub["unique_acceptable_per_pos_mean"], yerr=sub["unique_acceptable_per_pos_sd"],
                         fmt=f"{marker}-", color=color, capsize=2.5, label=f"{year} Cycle")

        # Panel C: Top-1 Choice Share (%)
        axes[2].errorbar(x_pos, sub["top1_choice_share_mean"] * 100, yerr=sub["top1_choice_share_sd"] * 100,
                         fmt=f"{marker}-", color=color, capsize=2.5, label=f"{year} Cycle")

    axes[0].axvline(7, color=PALETTE["slate"], linestyle=":", alpha=0.7, label="Baseline (C=20)")
    axes[0].set_title("A. Position Fill Rate vs. Interview Cap")
    axes[0].set_ylabel("Positions Filled (%)")
    axes[0].set_ylim(82.0, 100.8)
    axes[0].legend(frameon=False)

    axes[1].axvline(7, color=PALETTE["slate"], linestyle=":", alpha=0.7)
    axes[1].set_title("B. Candidate Pool Redistribution")
    axes[1].set_ylabel("Unique Acceptable / Position")

    axes[2].axvline(7, color=PALETTE["slate"], linestyle=":", alpha=0.7)
    axes[2].set_title("C. Applicant Top-Choice Match Share")
    axes[2].set_ylabel("Matched to #1 Choice (%)")

    for ax in axes:
        ax.set_xticks(x_pos)
        ax.set_xticklabels(labels, rotation=45, ha="right")
        ax.set_xlabel("Per-Applicant Interview Cap ($C_{\\max}$)")

    fig.tight_layout(pad=1.5)
    save_fig(fig, "fig2_interview_cap_phase_transition")


def plot_fig3_supply_expansion() -> None:
    df = pd.read_csv(DATA_DIR / "exp2_supply_expansion.csv")
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.3))

    styles = {
        "expand_existing_top": ("Expand Existing Programs (+1 Slot/Prog)", PALETTE["navy"], "o-"),
        "add_new_programs": ("Create New Single-Slot Programs", PALETTE["teal"], "s--"),
    }

    for mode, (label, color, fmt) in styles.items():
        sub = df[df["expansion_mode"] == mode]
        axes[0].errorbar(sub["added_slots"], sub["match_rate_all_mean"] * 100,
                         yerr=sub["match_rate_all_sd"] * 100, fmt=fmt, color=color, capsize=3, label=label)
        axes[1].errorbar(sub["added_slots"], sub["phd_match_rate_mean"] * 100,
                         yerr=sub["phd_match_rate_sd"] * 100, fmt=fmt, color=color, capsize=3,
                         label=f"PhD ({label.split()[0]})")
        axes[1].errorbar(sub["added_slots"], sub["ms_match_rate_mean"] * 100,
                         yerr=sub["ms_match_rate_sd"] * 100, fmt=fmt, color=color, alpha=0.55, capsize=3,
                         label=f"MS ({label.split()[0]})")

    axes[0].set_title("A. Overall Match Rate Elasticity (2027, N=441)")
    axes[0].set_xlabel("Added Residency Positions (+K)")
    axes[0].set_ylabel("Overall Applicant Match Rate (%)")
    axes[0].legend(frameon=False, loc="upper left")

    axes[1].set_title("B. Degree-Stratified Match Rate Scaling")
    axes[1].set_xlabel("Added Residency Positions (+K)")
    axes[1].set_ylabel("Subgroup Match Rate (%)")
    axes[1].legend(frameon=False, loc="upper left", fontsize=7.8)

    fig.tight_layout(pad=1.6)
    save_fig(fig, "fig3_supply_expansion_elasticity")


def plot_fig4_application_caps() -> None:
    df = pd.read_csv(DATA_DIR / "exp4_application_caps.csv")
    df["cap_label"] = df["app_cap"].apply(lambda x: "Uncapped" if x >= 999 else str(int(x)))
    x_pos = np.arange(len(df))
    labels = df["cap_label"].tolist()

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.3))

    # Panel A: Program Review Burden vs. Acceptable Pool
    ax1 = axes[0]
    ax1_twin = ax1.twinx()
    ax1_twin.spines["top"].set_visible(False)

    l1 = ax1.errorbar(x_pos, df["apps_avg_mean"], yerr=df["apps_avg_sd"],
                      fmt="o-", color=PALETTE["coral"], capsize=3, label="Mean Apps / Applicant")
    l2 = ax1_twin.errorbar(x_pos, df["unique_acceptable_per_pos_mean"], yerr=df["unique_acceptable_per_pos_sd"],
                           fmt="s--", color=PALETTE["navy"], capsize=3, label="Unique Acceptable / Slot")

    ax1.set_title("A. Screening Congestion vs. Candidate Access")
    ax1.set_xlabel("Hard Application Cap ($k_{\\max}$)")
    ax1.set_ylabel("Mean Applications Submitted", color=PALETTE["coral"])
    ax1_twin.set_ylabel("Unique Acceptable / Position", color=PALETTE["navy"])
    ax1.set_xticks(x_pos)
    ax1.set_xticklabels(labels, rotation=35, ha="right")

    lines = [l1, l2]
    ax1.legend(lines, [l.get_label() for l in lines], frameon=False, loc="center right")

    # Panel B: Position Fill Rate & Top-3 Choice Stability
    ax2 = axes[1]
    ax2.errorbar(x_pos, df["fill_rate_mean"] * 100, yerr=df["fill_rate_sd"] * 100, fmt="o-", color=PALETTE["teal"], capsize=3, label="Position Fill Rate (%)")
    ax2.errorbar(x_pos, df["top3_choice_share_mean"] * 100, yerr=df["top3_choice_share_sd"] * 100, fmt="d--", color=PALETTE["purple"], capsize=3, label="Matched to Top-3 Choice (%)")

    ax2.set_title("B. Fill Efficiency & Rank-Order Stability")
    ax2.set_xlabel("Hard Application Cap ($k_{\\max}$)")
    ax2.set_ylabel("Percentage (%)")
    ax2.set_xticks(x_pos)
    ax2.set_xticklabels(labels, rotation=35, ha="right")
    ax2.legend(frameon=False, loc="lower right")

    fig.tight_layout(pad=1.6)
    save_fig(fig, "fig4_application_caps")


def main() -> None:
    plot_fig1_validation()
    plot_fig2_interview_cap()
    plot_fig3_supply_expansion()
    plot_fig4_application_caps()
    print("\nAll publication figures generated successfully!")


if __name__ == "__main__":
    main()