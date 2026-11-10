"""
program_loader.py

Loads residency programs from:

    data/programs/programs.json

and converts them into Program objects.
"""

import json

from pathlib import Path

from src.program import Program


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

    positions = entry.get(
        "positions_this_year"
    )

    if positions is None:

        return 0

    return int(
        positions
    )


def load_programs(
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

        if match_only:

            if not entry["match_program"]:

                continue

        positions = determine_positions(
            entry
        )

        # Ignore programs that
        # are not recruiting.

        if positions == 0:
            continue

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

        #
        # Preserve original information
        # for future use.
        #

        program.name = entry[
            "program_name"
        ]

        program.track = entry[
            "track"
        ]

        program.match_program = entry[
            "match_program"
        ]

        program.match_code = entry[
            "match_code"
        ]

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

    return programs