"""
program_demand_validation.py

Compare simulated demand against historical Match demand.
"""

import pandas as pd


def build_program_demand_validation(
    programs,
    year=2026,
):
    records = []

    for program in programs.values():
        apps_hist = getattr(
            program,
            f"applications_received_{year}",
            None,
        )

        match_code_hist = getattr(
            program,
            f"match_code_{year}",
            None,
        )

        simulated_apps = len(program.applicants)

        records.append(
            {
                "Program": program.name,
                "Track": getattr(program, "track", None),
                "Simulated Applications": simulated_apps,
                "Historical Applications": apps_hist,
                "Participated": match_code_hist is not None,
                "Historical Desirability": getattr(
                    program,
                    "historical_desirability",
                    None,
                ),
                "Historical Sample Size": getattr(
                    program,
                    "historical_sample_size",
                    0,
                ),
                "Historical Reliability": getattr(
                    program,
                    "historical_reliability",
                    "Missing",
                ),
                "Historical Group": getattr(
                    program,
                    "historical_group",
                    None,
                ),
            }
        )

    df = pd.DataFrame(records)

    if df.empty:
        return {
            "program_demand_df": df,
            "program_demand_validation_df": df,
            "error_summary": {},
            "overall_error": 0.0,
            "group_validation_df": pd.DataFrame(),
        }

    #
    # 1. Compute Group Validation BEFORE filtering out grouped programs
    #
    group_records = []
    participating_df = df[df["Participated"] == True].copy()

    for group_name, group_df in participating_df.groupby("Historical Group"):
        if group_name is None or pd.isna(group_name):
            continue

        valid_hist = group_df["Historical Applications"].dropna()
        valid_hist = valid_hist[valid_hist > 5]

        if valid_hist.empty:
            continue

        simulated_apps = group_df["Simulated Applications"].sum()
        historical_apps = valid_hist.max()

        group_records.append(
            {
                "Historical Group": group_name,
                "Active Sites": len(group_df),
                "Simulated Applications": simulated_apps,
                "Historical Applications": historical_apps,
                "Absolute Error": abs(simulated_apps - historical_apps),
            }
        )

    group_validation_df = pd.DataFrame(group_records)
    group_validation_df.to_csv(
        "data/outputs/group_validation.csv",
        index=False,
    )

    #
    # 2. Single-Program Validation (excluding grouped umbrella programs)
    #
    validation_df = participating_df[
        (participating_df["Historical Group"].isna())
        & (participating_df["Historical Applications"].notna())
        & (participating_df["Historical Applications"] > 5)
    ].copy()

    sim_total = validation_df["Simulated Applications"].sum()
    hist_total = validation_df["Historical Applications"].sum()

    validation_df["Simulated Applicant Ratio"] = (
        validation_df["Simulated Applications"] / sim_total
        if sim_total > 0
        else 0.0
    )

    validation_df["Historical Applicant Ratio"] = (
        validation_df["Historical Applications"] / hist_total
        if hist_total > 0
        else 0.0
    )

    validation_df["Scaled Simulated Applications"] = (
        validation_df["Simulated Applicant Ratio"] * hist_total
    )

    validation_df["Absolute Error"] = (
        validation_df["Simulated Applicant Ratio"]
        - validation_df["Historical Applicant Ratio"]
    ).abs()

    error_summary = (
        validation_df.groupby("Historical Reliability")["Absolute Error"]
        .mean()
    )

    overall_error = float(validation_df["Absolute Error"].mean()) if not validation_df.empty else 0.0

    validation_df = validation_df.drop(columns=["Participated"])

    validation_df.to_csv(
        "data/outputs/program_validation.csv",
        index=False,
    )

    error_summary_df = pd.DataFrame(
        [
            {
                "Reliability": "Overall",
                "Average Absolute Error": overall_error,
            },
            *[
                {
                    "Reliability": reliability,
                    "Average Absolute Error": error,
                }
                for reliability, error in error_summary.items()
            ],
        ]
    )

    error_summary_df.to_csv(
        "data/outputs/program_validation_summary.csv",
        index=False,
    )

    return {
        "program_demand_df": df,
        "program_demand_validation_df": validation_df,
        "error_summary": error_summary.to_dict(),
        "overall_error": overall_error,
        "group_validation_df": group_validation_df,
    }