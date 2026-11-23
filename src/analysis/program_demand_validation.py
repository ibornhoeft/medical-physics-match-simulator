"""
program_demand_validation.py

Compare simulated demand
against 2020 demand.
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

        simulated_apps = len(
            program.applicants
        )

        records.append(
            {
                "Program":
                    program.name,

                "Track":
                    getattr(
                        program,
                        "track",
                        None,
                    ),

                "Simulated Applications":
                    simulated_apps,

                "Historical Applications":
                    apps_hist,

                "Participated":
                    match_code_hist is not None,

                "Historical Desirability":
                    getattr(
                        program,
                        "historical_desirability",
                        None,
                    ),

                "Historical Sample Size":
                    getattr(
                        program,
                        "historical_sample_size",
                        0,
                    ),

                "Historical Reliability":
                    getattr(
                        program,
                        "historical_reliability",
                        "Missing",
                    ),

                "Historical Group":
                    getattr(
                        program,
                        "historical_group",
                        None,
                    ),
            }
        )

    df = pd.DataFrame(records)

    # Only compare programs that participated in the Match AND have valid data (> 5 apps)
    validation_df = df[
        (df["Participated"] == True)
        & (df["Historical Applications"].notna())
        & (df["Historical Applications"] > 5)
    ].copy()

    # Scale-invariant market shares (automatically comparable across years regardless of total applicants)
    sim_total = validation_df["Simulated Applications"].sum()
    hist_total = validation_df["Historical Applications"].sum()

    validation_df["Simulated Applicant Ratio"] = (
        validation_df["Simulated Applications"] / sim_total
        if sim_total > 0 else 0.0
    )

    validation_df["Historical Applicant Ratio"] = (
        validation_df["Historical Applications"] / hist_total
        if hist_total > 0 else 0.0
    )

    # Also compute expected applications scaled to historical volume for intuitive comparison
    validation_df["Scaled Simulated Applications"] = (
        validation_df["Simulated Applicant Ratio"] * hist_total
    )

    validation_df["Absolute Error"] = (
        validation_df["Simulated Applicant Ratio"]
        - validation_df["Historical Applicant Ratio"]
    ).abs()

    # temporary

    # if df.empty:

    #     return {
    #         "program_demand_df":
    #             pd.DataFrame(),
    #         "program_demand_2020_df":
    #             pd.DataFrame(),
    #     }

    # validation_df = df[
    #     df[
    #         "Participated"
    #     ]
    #     == True
    # ].copy()

    # end of temporary

    error_summary = (
        validation_df
        .groupby(
            "Historical Reliability"
        )[
            "Absolute Error"
        ]
        .mean()
    )

    overall_error = (
        validation_df[
            "Absolute Error"
        ]
        .mean()
    )


    validation_df = validation_df.dropna(
        subset=[
            "Historical Applications"
        ]
    )

    validation_df = validation_df.drop(
        columns=[
            "Participated"
        ]
    )

    validation_df.to_csv(
        "data/outputs/program_validation.csv",
        index=False,
    )

    error_summary_df = pd.DataFrame(
        [
            {
                "Reliability": "Overall",
                "Average Absolute Error":
                    overall_error,
            },
            *[
                {
                    "Reliability":
                        reliability,
                    "Average Absolute Error":
                        error,
                }
                for (
                    reliability,
                    error,
                )
                in error_summary.items()
            ],
        ]
    )

    error_summary_df.to_csv(
        "data/outputs/program_validation_summary.csv",
        index=False,
    )

    group_records = []

    grouped = (
        validation_df
        .groupby(
            "Historical Group"
        )
    )

    for (
        group_name,
        group_df,
    ) in grouped:

        if (
            group_name is None
            or pd.isna(
                group_name
            )
        ):
            continue

        simulated_apps = (
            group_df[
                "Simulated Applications"
            ]
            .sum()
        )

        historical_apps = (
            group_df[
                "Historical Applications"
            ]
            .max()
        )

        error = abs(
            simulated_apps
            - historical_apps
        )

        group_records.append(
            {
                "Historical Group":
                    group_name,

                "Simulated Applications":
                    simulated_apps,

                "Historical Applications":
                    historical_apps,

                "Absolute Error":
                    error,
            }
        )

    group_validation_df = (
        pd.DataFrame(
            group_records
        )
    )

    group_validation_df.to_csv(
        "data/outputs/group_validation.csv",
        index=False,
    )

    return {
        "program_demand_df":
            df,

        "program_demand_2020_df":
            validation_df,

        "error_summary":
            error_summary.to_dict(),

        "overall_error":
            overall_error,

        "group_validation_df":
            group_validation_df,
    }