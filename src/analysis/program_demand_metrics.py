"""
program_demand_metrics.py

Program demand validation metrics.
"""

import pandas as pd


def compute_program_demand_metrics(
    programs,
):
    records = []

    for program in programs.values():

        records.append(
            {
                "Program":
                    program.name,

                "Applications":
                    len(
                        program.applicants
                    ),

                "Positions":
                    program.positions,

                "Applications Per Position":
                    (
                        len(
                            program.applicants
                        )
                        / program.positions
                    ),
            }
        )

    df = pd.DataFrame(
        records
    )

    return {
        "program_applications":
            df,
    }