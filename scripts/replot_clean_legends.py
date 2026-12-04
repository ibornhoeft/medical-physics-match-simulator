"""
replot_clean_legends.py

Regenerates Figures 2, 4, and A1 from existing CSVs in data/outputs/publication/
with repositioned legends so zero data lines intersect legend text.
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

DATA_DIR = Path("data/outputs/publication")


def replot_fig2() -> None:
    c_df = pd.read_csv(DATA_DIR / "cmax_sweep_2020_2027.csv")
    all_years = sorted(c_df["year"].unique())
    caps = sorted(c_df["C_max"].unique())
    x_pos = np.arange(len(caps))
    labels = tuple("∞" if c == 999 else str(int(c)) for c in caps)

    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.5))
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
    axes[0].legend(ncol=2, frameon=False, fontsize=7.5, loc="lower center")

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


def replot_fig4() -> None:
    k_df = pd.read_csv(DATA_DIR / "refined_appcap_starvation.csv")
    xk = np.arange(len(k_df))
    k_labels = tuple("∞" if int(k) == 999 else str(int(k)) for k in k_df["app_cap"])

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.3))
    ax1 = axes[0]
    ax1_t = ax1.twinx()
    ax1_t.spines["top"].set_visible(False)

    l1 = ax1.errorbar(xk, k_df["apps_per_applicant_mean"], yerr=k_df["apps_per_applicant_sd"],
                      fmt="o-", color=PALETTE["coral"], capsize=3, label="Mean Apps / Applicant")
    l2 = ax1_t.errorbar(xk, k_df["unranked_app_waste_mean"] * 100, yerr=k_df["unranked_app_waste_sd"] * 100,
                        fmt="s--", color=PALETTE["navy"], capsize=3, label="Unranked App Waste (%)")
    ax1.set_title("A. Application Load & Unranked Waste")
    ax1.set_xlabel("Hard Application Cap ($k_{\\max}$)")
    ax1.set_ylabel("Mean Applications Submitted", color=PALETTE["coral"])
    ax1_t.set_ylabel("Unranked Application Waste (%)", color=PALETTE["navy"])
    ax1.set_xticks(xk)
    ax1.set_xticklabels(k_labels, rotation=40)
    ax1.legend((l1, l2), (l1.get_label(), l2.get_label()), frameon=False, loc="upper left")

    axes[1].errorbar(xk, k_df["overall_fill_rate_mean"] * 100, yerr=k_df["overall_fill_rate_sd"] * 100,
                     fmt="o-", color=PALETTE["teal"], capsize=3, label="Overall Fill Rate (%)")
    axes[1].errorbar(xk, k_df["bottom25_fill_rate_mean"] * 100, yerr=k_df["bottom25_fill_rate_sd"] * 100,
                     fmt="s--", color=PALETTE["purple"], capsize=3, label="Bottom-25% Desirability Fill (%)")
    axes[1].set_title("B. Overall vs. Low-Desirability Fill Rate")
    axes[1].set_xlabel("Hard Application Cap ($k_{\\max}$)")
    axes[1].set_ylabel("Positions Filled (%)")
    axes[1].set_xticks(xk)
    axes[1].set_xticklabels(k_labels, rotation=40)
    axes[1].legend(frameon=False, loc="lower right")

    fig.tight_layout(pad=1.6)
    save_fig(fig, "fig4_application_caps")


def replot_figA1() -> None:
    df = pd.read_csv(DATA_DIR / "appendix_full_sensitivity_2027.csv")
    caps = sorted(df["C_max"].unique())
    x_pos = np.arange(len(caps))
    labels = tuple("∞" if c == 999 else str(int(c)) for c in caps)

    fig, axes = plt.subplots(2, 2, figsize=(11.0, 7.8))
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
        ax.legend(title="Value", frameon=False, fontsize=8, loc="lower center", ncol=2)

    fig.tight_layout(pad=1.6)
    save_fig(fig, "figA1_parameter_sensitivity")


def main() -> None:
    replot_fig2()
    replot_fig4()
    replot_figA1()


if __name__ == "__main__":
    main()