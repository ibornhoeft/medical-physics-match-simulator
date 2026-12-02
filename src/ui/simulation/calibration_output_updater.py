"""
calibration_output_updater.py

Updates calibration validation CSV outputs from multi-trial cumulative application counts.
"""

from collections import Counter


def update_calibration_validation_outputs(
    cal_metrics: dict,
    cumulative_prog_apps: Counter,
    trials: int,
) -> None:
    avg_apps_map = {prog: total / trials for prog, total in cumulative_prog_apps.items()}

    val_df = cal_metrics.get("program_demand_validation_df")
    if val_df is not None and not val_df.empty:
        val_df["Simulated Applications"] = val_df["Program"].map(avg_apps_map).fillna(0.0)
        sim_total = val_df["Simulated Applications"].sum()
        hist_total = val_df["Historical Applications"].sum()

        val_df["Simulated Applicant Ratio"] = (
            val_df["Simulated Applications"] / sim_total if sim_total > 0 else 0.0
        )
        val_df["Scaled Simulated Applications"] = (
            val_df["Simulated Applicant Ratio"] * hist_total
        )
        val_df["Absolute Error"] = (
            val_df["Simulated Applicant Ratio"] - val_df["Historical Applicant Ratio"]
        ).abs()

        cal_metrics["overall_error"] = float(val_df["Absolute Error"].mean())
        cal_metrics["error_summary"] = (
            val_df.groupby("Historical Reliability")["Absolute Error"].mean().to_dict()
        )
        val_df.to_csv("data/outputs/program_validation.csv", index=False)

    grp_df = cal_metrics.get("group_validation_df")
    if grp_df is not None and not grp_df.empty:
        full_df = cal_metrics.get("program_demand_df")
        if full_df is not None and not full_df.empty:
            full_df["Avg Simulated"] = full_df["Program"].map(avg_apps_map).fillna(0.0)
            group_sums = (
                full_df[full_df["Participated"] == True]
                .groupby("Historical Group")["Avg Simulated"]
                .sum()
            )
            grp_df["Simulated Applications"] = (
                grp_df["Historical Group"].map(group_sums).fillna(0.0)
            )
            grp_df["Absolute Error"] = (
                grp_df["Simulated Applications"] - grp_df["Historical Applications"]
            ).abs()
            grp_df.to_csv("data/outputs/group_validation.csv", index=False)