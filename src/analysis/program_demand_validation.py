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

    return {
        "program_demand_df":
            df,

        "program_demand_2020_df":
            validation_df,
    }