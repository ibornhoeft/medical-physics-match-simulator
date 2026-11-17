"""
program_demand_validation.py

Compare simulated demand
against 2020 demand.
"""

import pandas as pd


def build_program_demand_validation(
    programs,
):
    records = []

    for program in programs.values():

        apps_2020 = getattr(
            program,
            "applications_received_2020",
            None,
        )

        match_program_2020 = getattr(
            program,
            "match_program_2020",
            False,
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

                "2020 Applications":
                    apps_2020,

                "Participated 2020":
                    match_program_2020,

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
            }
        )

    print()
    print(
        "Programs received by validation:",
        len(programs)
    )
    print(
        "Records generated:",
        len(records)
    )
    print()

    df = pd.DataFrame(records)

    print(
        "DataFrame columns:",
        list(df.columns)
    )

    validation_df = df[
        df[
            "Participated 2020"
        ]
        == True
    ].copy()

    validation_df[
        "Simulated Applicant Ratio"
    ] = (
        validation_df[
            "Simulated Applications"
        ]
        / validation_df[
            "Simulated Applications"
        ].sum()
    )

    validation_df[
        "Historical Applicant Ratio"
    ] = (
        validation_df[
            "2020 Applications"
        ]
        / validation_df[
            "2020 Applications"
        ].sum()
    )

    validation_df[
        "Absolute Error"
    ] = (
        validation_df[
            "Simulated Applicant Ratio"
        ]
        - validation_df[
            "Historical Applicant Ratio"
        ]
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
    #         "Participated 2020"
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
            "2020 Applications"
        ]
    )

    validation_df = validation_df.drop(
        columns=[
            "Participated 2020"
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

    return {
        "program_demand_df":
            df,

        "program_demand_2020_df":
            validation_df,

        "error_summary":
            error_summary.to_dict(),

        "overall_error":
            overall_error,
    }