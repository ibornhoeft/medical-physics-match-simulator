"""
program_loader.py

Loads residency programs from:

    data/programs/programs.json

and converts them into Program objects.
"""

import json
from pathlib import Path

from src.models.config import SimulationConfig
from src.models.program import Program
from src.data.set_year import get_year_values

PROGRAM_DATABASE = Path("data/programs/programs.json")


def determine_positions(
    entry,
    year,
):
    """
    Convert JSON position information into a usable number.
    Falls back to positions_2027 (or 1) if the program participated
    in the Match that year (match_code is not None) but positions
    was left blank (None).
    """

    values = get_year_values(
        entry,
        year,
    )

    positions = values["positions"]
    match_code = values["match_code"]

    if positions is not None:
        return int(positions)

    if match_code is not None:
        fallback_pos = entry.get("positions_2027")
        if fallback_pos is not None and int(fallback_pos) > 0:
            return int(fallback_pos)
        return 1

    return 0


def load_programs(
    year=2027,
    match_only=None,
    default_desirability_std=None,
    config: SimulationConfig | None = None,
):
    """
    Returns:
        dict[int, Program]
    """
    cfg = config or SimulationConfig()
    if match_only is None:
        match_only = cfg.match_only
    if default_desirability_std is None:
        default_desirability_std = cfg.default_desirability_std


    with open(
        PROGRAM_DATABASE,
        "r",
        encoding="utf-8",
    ) as f:
        data = json.load(f)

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

        # Ignore programs that are not recruiting.
        if positions == 0:
            continue

        desirability = entry.get(
            "historical_desirability"
        )

        if desirability is None:
            desirability = (
                cfg.new_imaging_desirability
                if entry.get("track") == "Imaging"
                else cfg.new_therapy_desirability
            )

        program = Program(
            id=program_id,
            desirability=desirability,
            positions=positions,
        )

        program.name = entry["program_name"]
        program.track = entry["track"]
        program.match_program = year_match_code is not None
        program.match_code = year_match_code
        program.phd_required = entry.get(
            f"phd_{year}",
            False,
        )
        program.historical_group = entry.get(
            "historical_group"
        )

        for y in range(2020, 2028):
            setattr(
                program,
                f"positions_{y}",
                entry.get(f"positions_{y}"),
            )
            setattr(
                program,
                f"applications_received_{y}",
                entry.get(f"applications_received_{y}"),
            )
            setattr(
                program,
                f"match_code_{y}",
                entry.get(f"match_code_{y}"),
            )
            setattr(
                program,
                f"phd_{y}",
                entry.get(f"phd_{y}", False),
            )

        program.positions_raw = entry.get("positions_raw")
        program.historical_desirability = entry.get("historical_desirability")
        program.historical_sample_size = entry.get("historical_sample_size", 0)
        program.historical_reliability = entry.get(
            "historical_reliability",
            "Missing",
        )

        # ratio_std = entry.get("historical_applicant_ratio_std")
        # if ratio_std is not None and ratio_std > 0:
        #     program.desirability_std = ratio_std / 0.542678
        # else:
        #     program.desirability_std = default_desirability_std

        desirability_std = entry.get("historical_desirability_std")
        if desirability_std is not None and desirability_std > 0:
            program.desirability_std = desirability_std
        else:
            program.desirability_std = default_desirability_std

        programs[program_id] = program
        program_id += 1

    return programs