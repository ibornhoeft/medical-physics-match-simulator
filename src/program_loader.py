"""
program_loader.py

Loads residency programs from:

    data/programs/programs.json

and converts them into Program objects.
"""

import json

from pathlib import Path

from src.program import Program

from src.data.set_year import (
    get_year_values,
)

PROGRAM_DATABASE = (
    Path("data/programs/programs.json")
)


def compute_desirability(
    prestige,
    research_activity,
):
    """
    Convert prestige and research activity
    into a normalized desirability score.

    Range:
        0.0 -> 1.0
    """

    raw_score = (
        0.8 * prestige
        +
        0.2 * research_activity
    )

    return (
        raw_score - 1.0
    ) / 4.0


def determine_positions(
    entry,
    year,
):
    """
    Convert JSON position information
    into a usable number.

    Current policy:

        known positions
            -> use directly

        unknown positions
            -> assume 0

    Future versions can replace this
    with a more sophisticated strategy.
    """

    values = get_year_values(
        entry,
        year,
    )

    positions = values[
        "positions"
    ]

    if positions is None:
        return 0

    return int(
        positions
    )

def load_programs(
    year=2027,
    match_only=False,
):
    """
    Returns:

        dict[int, Program]
    """

    with open(
        PROGRAM_DATABASE,
        "r",
        encoding="utf-8",
    ) as f:

        data = json.load(
            f
        )

    programs = {}

    program_id = 0

    for entry in data:

        year_match_code = entry.get(
            f"match_code_{year}"
        )

        if match_only:

            if year_match_code is None:

                continue

        positions = determine_positions(
            entry,
            year,
        )

        # Ignore programs that
        # are not recruiting.

        if positions == 0:
            continue

        desirability = entry.get(
            "historical_desirability"
        )

        if desirability is None:

            desirability = (
                compute_desirability(
                    entry["prestige"],
                    entry[
                        "research_activity"
                    ],
                )
            )

        program = Program(
            id=program_id,
            desirability=desirability,
            positions=positions,
        )

        program.name = entry[
            "program_name"
        ]

        program.track = entry[
            "track"
        ]

        program.match_program = (
            year_match_code is not None
        )

        program.match_code = (
            year_match_code
        )

        program.phd_required = entry.get(
            f"phd_{year}",
            False,
        )

        program.historical_group = (
            entry.get(
                "historical_group"
            )
        )


        for year in range(2020, 2028):

            setattr(
                program,
                f"positions_{year}",
                entry.get(
                    f"positions_{year}"
                ),
            )

            setattr(
                program,
                f"applications_received_{year}",
                entry.get(
                    f"applications_received_{year}"
                ),
            )

            setattr(
                program,
                f"match_code_{year}",
                entry.get(
                    f"match_code_{year}"
                ),
            )

            setattr(
                program,
                f"phd_{year}",
                entry.get(
                    f"phd_{year}",
                    False,
                ),
            )

        program.prestige = entry[
            "prestige"
        ]

        program.research_activity = (
            entry[
                "research_activity"
            ]
        )

        program.positions_raw = (
            entry[
                "positions_raw"
            ]
        )

        program.historical_desirability = (
            entry.get(
                "historical_desirability"
            )
        )

        program.historical_sample_size = (
            entry.get(
                "historical_sample_size",
                0,
            )
        )

        program.historical_reliability = (
            entry.get(
                "historical_reliability",
                "Missing",
            )
        )

        programs[
            program_id
        ] = program

        program_id += 1

    # print()

    # print(
    #     f"Loaded "
    #     f"{len(programs)} "
    #     f"active programs."
    # )

    # print()

    print(
        f"Loaded {len(programs)} programs."
    )

    return programs